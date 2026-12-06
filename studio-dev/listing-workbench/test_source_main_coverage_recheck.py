import hashlib
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from source_main_coverage_recheck import (
    POLICY, REVIEW_FLAGS, digest, mapped_mask, supplemental_measurement,
)


class SourceMainCoverageRecheckTest(unittest.TestCase):
    def test_additional_mask_replays_only_for_same_verified_source_and_native_delivery(self):
        initial = Image.new('L', (12, 12))
        initial.paste(255, (0, 0, 3, 3))
        extra = Image.new('L', (20, 20))
        extra.paste(255, (9, 9, 16, 16))
        record = {'imageSha256': 'main-sha', 'taskId': 'original-task',
                  'sourceSha256': 'source-sha', 'sourceMaskSha256': 'first-mask',
                  'mappedMaskSha256': 'mapped-first-mask', 'foregroundAlphaSha256': 'alpha-sha',
                  'geometry': {'sourceBox': [4, 4, 16, 16], 'sourceSize': [20, 20]}}
        old_task = {'results': [{'sourcePixelMainProof': record}]}
        proof = {'policy': POLICY, 'baseTaskId': 'original-task', 'baseDigest': digest(old_task),
                 'nativeImageSha256': 'main-sha', 'maskUrl': 'new-mask', 'maskSha256': 'new-mask-sha',
                 'mappedMaskPixelSha256': hashlib.sha256(mapped_mask(initial, extra, record).tobytes()).hexdigest(),
                 'review': {**dict.fromkeys(REVIEW_FLAGS, True), 'issues': [], 'observations': 'Only cloth.'}}
        proof['digest'] = digest(proof)

        class Engine:
            def get(self, task_id):
                return old_task

            def asset(self, url):
                return extra, 'new-mask-sha'

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'source-coverage.sqlite3'
            with closing(sqlite3.connect(path)) as db, db:
                db.execute('CREATE TABLE source_consensus_measurements (sha TEXT PRIMARY KEY, body TEXT NOT NULL)')
                db.execute('INSERT INTO source_consensus_measurements VALUES (?, ?)', ('main-sha', json.dumps(proof)))
            with patch('source_main_measurement.storage', side_effect=lambda: sqlite3.connect(path)):
                updated, found = supplemental_measurement(record, initial, Engine())
                self.assertEqual(updated.getpixel((0, 0)), 255)
                self.assertEqual(updated.getpixel((7, 7)), 255)
                self.assertEqual(initial.getpixel((7, 7)), 0)
                self.assertEqual(found['digest'], proof['digest'])
                jpeg = {**record, 'imageSha256': 'encoded-jpeg', 'encodingParent': {'imageSha256': 'main-sha'}}
                encoded_result, _ = supplemental_measurement(jpeg, initial, Engine())
                self.assertEqual(encoded_result.tobytes(), updated.tobytes())
                changed = {**record, 'sourceSha256': 'different-source'}
                with self.assertRaisesRegex(ValueError, '不一致'):
                    supplemental_measurement(changed, initial, Engine())
