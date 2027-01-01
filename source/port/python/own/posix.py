# The module posix (after Modules/posixmodule.c).

import _posix
from _structseq import make as _make

error = OSError
F_OK, X_OK, W_OK, R_OK = 0, 1, 2, 4
O_RDONLY, O_WRONLY, O_RDWR = 0, 1, 2
O_CREAT, O_EXCL, O_NOCTTY, O_TRUNC, O_APPEND, O_NONBLOCK = 64, 128, 256, 512, 1024, 2048
O_NDELAY, O_DSYNC, O_SYNC, O_RSYNC, O_CLOEXEC, O_DIRECTORY, O_NOFOLLOW = 2048, 4096, 1052672, 1052672, 524288, 65536, 131072
EX_OK, EX_USAGE, EX_DATAERR, EX_NOINPUT, EX_SOFTWARE, EX_OSERR, EX_IOERR = 0, 64, 65, 66, 70, 71, 74
WNOHANG, WUNTRACED, WCONTINUED = 1, 2, 8
_have_functions = []

stat_result = _make('os.stat_result', 'st_mode st_ino st_dev st_nlink st_uid st_gid st_size st_atime st_mtime st_ctime',
                    'st_atime_ns st_mtime_ns st_ctime_ns st_blksize st_blocks st_rdev',
                    "stat_result: Result from stat, fstat, or lstat.")
terminal_size = _make('os.terminal_size', 'columns lines', doc='A tuple of (columns, lines) for holding terminal window size')
times_result = _make('posix.times_result', 'user system children_user children_system elapsed')
uname_result = _make('posix.uname_result', 'sysname nodename release version machine')


def _path(path, name='stat', number=False):
    if isinstance(path, bytes):
        return path.decode('utf-8', 'surrogateescape')
    if isinstance(path, str):
        if '\0' in path:
            raise ValueError('embedded null character in path' if name == 'stat' else 'embedded null byte')
        return path
    if number and isinstance(path, int):
        return '/proc/self/fd/%d' % path
    if hasattr(path, '__fspath__'):
        return _path(path.__fspath__(), name)
    raise TypeError('%s: path should be string, bytes%s, not %s' % (
        name, ', os.PathLike or integer' if number else ' or os.PathLike', type(path).__name__))


def _ok(r, *names):
    if isinstance(r, int) and r < 0:
        raise OSError(-r, strerror(-r), *names)
    return r


def strerror(code, /):
    """Translate an error code to a message string."""
    from _loup import strerror as text
    return text(code)


def fspath(path):
    """Return the file system path representation of the object."""
    if isinstance(path, (str, bytes)):
        return path
    try:
        r = type(path).__fspath__(path)
    except AttributeError:
        raise TypeError('expected str, bytes or os.PathLike object, not ' + type(path).__name__) from None
    if isinstance(r, (str, bytes)):
        return r
    raise TypeError('expected %s.__fspath__() to return str or bytes, not %s' % (type(path).__name__, type(r).__name__))


getpid = _posix.getpid
getppid = _posix.getppid
getuid = _posix.getuid
geteuid = _posix.getuid
urandom = _posix.urandom


def getgid():
    return stat('/proc/self').st_gid


getegid = getgid


def _result(t, name):
    if len(t) == 1:
        raise OSError(-t[0], strerror(-t[0]), name)
    dev, ino, mode, nlink, uid, gid, rdev, size, atime, mtime, ctime, blksize, blocks = t
    return stat_result((mode, ino, dev, nlink, uid, gid, size, atime, mtime, ctime, atime * 1000000000, mtime * 1000000000,
                        ctime * 1000000000, blksize, blocks, rdev))


def stat(path, *, dir_fd=None, follow_symlinks=True):
    """Perform a stat system call on the given path."""
    return _result(_posix.stat(_path(path, 'stat', True), not follow_symlinks), path)


def lstat(path, *, dir_fd=None):
    """Perform a stat system call on the given path, without following symbolic links."""
    return _result(_posix.stat(_path(path, 'lstat'), True), path)


def fstat(fd):
    """Perform a stat system call on the given file descriptor."""
    t = _posix.stat('/proc/self/fd/%d' % fd, False)
    if len(t) == 1:
        raise OSError(9, strerror(9))
    return _result(t, fd)


def access(path, mode, *, dir_fd=None, effective_ids=False, follow_symlinks=True):
    """Use the real uid/gid to test for access to a path."""
    return _posix.access(_path(path, 'access'), mode) >= 0


def open(path, flags, mode=511, *, dir_fd=None):
    """Open a file for low level IO.  Returns a file descriptor (integer)."""
    name = _path(path, 'open')
    if flags & O_CREAT and flags & O_EXCL:
        how = 5
    elif flags & 3 == O_RDONLY:
        how = 0
    elif flags & O_APPEND:
        how = 3
    elif flags & O_CREAT:
        how = 2 if flags & O_TRUNC else 1
    else:
        if flags & 3 == O_WRONLY or flags & O_TRUNC:
            _result(_posix.stat(name, False), path)
        how = 2 if flags & O_TRUNC else 4
    return _ok(_posix.open(name, how, mode), path)


def close(fd):
    """Close a file descriptor."""
    _ok(_posix.close(fd))


def read(fd, length, /):
    """Read from a file descriptor.  Returns a bytes object."""
    if length < 0:
        raise OSError(22, strerror(22))
    return _ok(_posix.read(fd, length))


def write(fd, data, /):
    """Write a bytes object to a file descriptor."""
    if isinstance(data, str):
        raise TypeError("a bytes-like object is required, not 'str'")
    return _ok(_posix.write(fd, data))


def lseek(fd, position, how, /):
    """Set the position of a file descriptor.  Return the new position."""
    return _ok(_posix.seek(fd, position, how))


def ftruncate(fd, length, /):
    """Truncate a file, specified by file descriptor, to a specific length."""
    _ok(_posix.truncate(fd, length))


def truncate(path, length):
    fd = open(path, O_RDWR)
    try:
        ftruncate(fd, length)
    finally:
        close(fd)


def fsync(fd):
    """Force write of fd to disk."""
    _ok(_posix.sync(fd))


fdatasync = fsync


def isatty(fd, /):
    """Return True if the fd is connected to a terminal."""
    return _posix.isatty(fd)


def dup2(fd, fd2, inheritable=True):
    """Duplicate file descriptor."""
    return _ok(_posix.dup2(fd, fd2))


def pipe():
    """Create a pipe."""
    return _posix.pipe()


def get_inheritable(fd, /):
    return False


def set_inheritable(fd, inheritable, /):
    pass


def listdir(path=None):
    """Return a list containing the names of the files in the directory."""
    name = '.' if path is None else _path(path, 'listdir', True)
    s = stat(name)
    if s.st_mode & 0o170000 != 0o040000:
        raise NotADirectoryError(20, strerror(20), path)
    if _posix.access(name, 4) < 0:
        raise PermissionError(13, strerror(13), path)
    names = _posix.names(name)
    return [n.encode() for n in names] if isinstance(path, bytes) else names


class DirEntry:
    __module__ = 'posix'

    def __init__(self, directory, name):
        self.name = name
        self.path = directory + name if directory.endswith('/') else directory + '/' + name

    def inode(self):
        return lstat(self.path).st_ino

    def stat(self, *, follow_symlinks=True):
        return stat(self.path, follow_symlinks=follow_symlinks)

    def _is(self, kind, follow):
        try:
            return stat(self.path, follow_symlinks=follow).st_mode & 0o170000 == kind
        except FileNotFoundError:
            return False

    def is_dir(self, *, follow_symlinks=True):
        return self._is(0o040000, follow_symlinks)

    def is_file(self, *, follow_symlinks=True):
        return self._is(0o100000, follow_symlinks)

    def is_symlink(self):
        return self._is(0o120000, False)

    def is_junction(self):
        return False

    def __fspath__(self):
        return self.path

    def __repr__(self):
        return '<DirEntry %r>' % self.name


class _scandir:
    def __init__(self, path):
        self._entries = iter([DirEntry(path, n) for n in listdir(path)])

    def __iter__(self):
        return self

    def __next__(self):
        return next(self._entries)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        self._entries = iter(())


def scandir(path=None):
    """Return an iterator of DirEntry objects for given path."""
    return _scandir('.' if path is None else _path(path, 'scandir'))


def mkdir(path, mode=511, *, dir_fd=None):
    """Create a directory."""
    _ok(_posix.mkdir(_path(path, 'mkdir'), mode), path)


def rmdir(path, *, dir_fd=None):
    """Remove a directory."""
    _ok(_posix.rmdir(_path(path, 'rmdir')), path)


def unlink(path, *, dir_fd=None):
    """Remove a file (same as remove())."""
    _ok(_posix.unlink(_path(path, 'unlink')), path)


def remove(path, *, dir_fd=None):
    """Remove a file (same as unlink())."""
    _ok(_posix.unlink(_path(path, 'remove')), path)


def rename(src, dst, *, src_dir_fd=None, dst_dir_fd=None):
    """Rename a file or directory."""
    _ok(_posix.rename(_path(src, 'rename'), _path(dst, 'rename')), src, None, dst)


replace = rename


def link(src, dst, *, src_dir_fd=None, dst_dir_fd=None, follow_symlinks=True):
    """Create a hard link to a file."""
    _ok(_posix.link(_path(src, 'link'), _path(dst, 'link')), src, None, dst)


def symlink(src, dst, target_is_directory=False, *, dir_fd=None):
    """Create a symbolic link pointing to src named dst."""
    _ok(_posix.symlink(_path(src, 'symlink'), _path(dst, 'symlink')), src, None, dst)


def readlink(path, *, dir_fd=None):
    """Return a string representing the path to which the symbolic link points."""
    if lstat(path).st_mode & 0o170000 != 0o120000:
        raise OSError(22, strerror(22), path)
    return _posix.readlink(_path(path, 'readlink'))


def chmod(path, mode, *, dir_fd=None, follow_symlinks=True):
    """Change the access permissions of a file."""
    _ok(_posix.chmod(_path(path, 'chmod', True), mode), path)


def utime(path, times=None, *, ns=None, dir_fd=None, follow_symlinks=True):
    """Set the access and modified time of path."""
    at = times[1] if times else ns[1] // 1000000000 if ns else _posix.now() // 1000000000
    _ok(_posix.utime(_path(path, 'utime', True), int(at)), path)


def chdir(path):
    """Change the current working directory to the specified path."""
    _ok(_posix.chdir(_path(path, 'chdir', True)), path)


def getcwd():
    """Return a unicode string representing the current working directory."""
    return _posix.getcwd()


def getcwdb():
    """Return a bytes string representing the current working directory."""
    return _posix.getcwd().encode()


def umask(mask, /):
    """Set the current numeric umask and return the previous umask."""
    fd = _posix.open('/proc/self/status', 0, 0)
    text = _posix.read(fd, 4096).decode()
    _posix.close(fd)
    was = [l for l in text.split('\n') if l.startswith('Umask:')]
    _posix.umask(mask)
    return int(was[0].split()[1], 8) if was else 0o22


environ = {}
for _e in _posix.environ():
    _k, _, _v = _e.partition('=')
    environ[_k.encode()] = _v.encode()


def putenv(name, value, /):
    """Change or add an environment variable."""
    _posix.setenv(_path(name), _path(value))


def unsetenv(name, /):
    """Delete an environment variable."""
    _posix.setenv(_path(name), None)


def kill(pid, signal, /):
    """Kill a process with a signal."""
    _ok(_posix.kill(pid, signal))


def system(command):
    """Execute the command in a subshell."""
    return _posix.system(_path(command, 'system'))


def WIFEXITED(status):
    return status & 127 == 0


def WEXITSTATUS(status):
    return status >> 8 & 255


def WIFSIGNALED(status):
    return 0 < status & 127 < 127


def WTERMSIG(status):
    return status & 127


WNOHANG, WUNTRACED, WCONTINUED = 1, 2, 8


def WIFSTOPPED(status):
    """Return True if the process returning status was stopped."""
    return status & 255 == 127


def WSTOPSIG(status):
    """Return the signal that stopped the process that provided the status value."""
    return status >> 8 & 255


def waitpid(pid, options, /):
    """Wait for completion of a given child process."""
    import errno
    raise ChildProcessError(errno.ECHILD, strerror(errno.ECHILD))


def wait():
    """Wait for completion of a child process."""
    return waitpid(-1, 0)


def waitstatus_to_exitcode(status):
    """Convert a wait status to an exit code."""
    return -(status & 127) if status & 127 else status >> 8


def uname():
    """Return an object identifying the current operating system."""
    def one(name):
        fd = _posix.open('/proc/sys/kernel/' + name, 0, 0)
        text = _posix.read(fd, 1000).decode().strip()
        _posix.close(fd)
        return text
    return uname_result(('Linux', one('hostname'), one('osrelease'), one('version'), 'x86_64'))


def cpu_count():
    """Return the number of logical CPUs in the system."""
    return len([n for n in _posix.names('/sys/devices/system/cpu') if n[3:].isdigit() and n.startswith('cpu')]) or None


def getlogin():
    raise OSError(6, strerror(6))


def get_terminal_size(fd=None, /):
    raise OSError(25, strerror(25))


def _exit(status):
    """Exit to the system with specified status, without normal exit processing."""
    raise SystemExit(status)


def abort():
    """Abort the interpreter immediately."""
    _posix.kill(getpid(), 6)


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
