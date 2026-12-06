from pathlib import Path

root = Path(__file__).resolve().parents[1]
source = (root/'automation/switch_dimension_release_20261103.py').read_text(encoding='utf-8')
source = source.replace('tested dimensions EXE', 'tested global patent policy EXE')
source = source.replace("release = Path('D:/AmazonAgentReleases/20261103-dimension-match')", "release = Path('D:/AmazonAgentReleases/20261103-patent-policy')")
source = source.replace("old = Path('D:/AmazonAgentReleases/20261103-quote-pricing/AmazonAgent/AmazonAgent.exe')", "old = Path('D:/AmazonAgentReleases/20261103-dimension-match/AmazonAgent/AmazonAgent.exe')")
source = source.replace('dimension-match-deployment-20261103.json', 'patent-policy-deployment-20261103.json')
source = source.replace("'sourcingAgentCenterApi':92,'pipeline':21,'bundledDimensions':'passed'", "'selectionAgentCenterApi':90,'pipeline':22,'bundledGlobalPatentDecision':'passed'")
source = source.replace("'failed', 'cancelled', 'paused')", "'failed', 'cancelled', 'paused', 'awaiting_manual', 'needs_revision')")
# Freeze all real woven submissions as well as the earlier library attempt ledger.
source = source.replace('before = snapshot()', '''protected_receipts = [root/'automation/data'/name for name in (
    'woven-erp-library-operation-20261103.json', 'woven-add-amazon-operation-20261103.json',
    'woven-store-draft-save-operation-20261103.json', 'woven-publish-operation-20261103.json')]
receipt_hashes = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in protected_receipts}
before = snapshot()''')
source = source.replace('record = {', '''assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == digest for p, digest in receipt_hashes.items())
record = {'protectedPublicationReceiptHashes': receipt_hashes,''')
(root/'automation/switch_patent_policy_release_20261103.py').write_text(source, encoding='utf-8')
print('Prepared switch with database and publication receipt preservation')
