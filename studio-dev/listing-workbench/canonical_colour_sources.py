"""Reuse exact normalized source pixels during one account worker's lifetime.

Original upload URLs and byte hashes stay in each caller's receipt. No model
intent, unknown result, quality flag or historical record is rewritten.
"""
import copy,hashlib,threading
from collections import OrderedDict
import app_paths

LOCK=threading.RLock()
CACHE=OrderedDict()


def normalize(url,asset,cache):
    original,digest=asset(url);rgba=original.convert('RGBA')
    pixel_sha=hashlib.sha256(rgba.tobytes()).hexdigest()
    key=(str(app_paths.DATA.resolve()),rgba.size,pixel_sha)
    with LOCK:
        normalized=CACHE.get(key)
        if normalized is not None:
            image,actual=asset(normalized['url'])
            if (actual!=normalized['sha256'] or image.size!=rgba.size
                or hashlib.sha256(image.convert('RGBA').tobytes()).hexdigest()!=pixel_sha):
                raise ValueError('规范化源图缓存字节已变化，保留原记录且未创建新模型意图')
            CACHE.move_to_end(key)
        else:
            normalized=cache(rgba)
            CACHE[key]=copy.deepcopy(normalized)
            while len(CACHE)>96:CACHE.popitem(last=False)
        return {'source':copy.deepcopy(normalized),'original':url,'originalSha256':digest,
            'normalization':'exif_transpose_to_lossless_rgba_png','width':original.width,'height':original.height}
