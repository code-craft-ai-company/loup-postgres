from _hashes import make as _make

SHA1Type, sha1 = _make('_sha1', 'sha1', 'sha1', 20, 64)


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
