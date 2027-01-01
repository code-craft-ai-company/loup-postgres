from _hashes import make as _make

MD5Type, md5 = _make('_md5', 'md5', 'md5', 16, 64)


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
