def choose(root, types):
    # Use the Windows file chooser even on embedded Python without Tcl.
    import ctypes as c
    from ctypes import wintypes as w
    class OpenFile(c.Structure):
        _fields_=[('size',w.DWORD),('owner',w.HWND),('instance',w.HINSTANCE),
            ('filters',w.LPCWSTR),('custom',w.LPWSTR),('capacity',w.DWORD),
            ('index',w.DWORD),('file',w.LPWSTR),('limit',w.DWORD),
            ('name',w.LPWSTR),('titleLimit',w.DWORD),('folder',w.LPCWSTR),
            ('title',w.LPCWSTR),('flags',w.DWORD),('offset',w.WORD),('ext',w.WORD),
            ('defaultExt',w.LPCWSTR),('data',w.LPARAM),('hook',c.c_void_p),
            ('template',w.LPCWSTR),('reserved',c.c_void_p),('unused',w.DWORD),('more',w.DWORD)]
    of=OpenFile()
    of.size=c.sizeof(of)
    of.filters='模型与工程\0'+';'.join('*.'+s for s in types)+'\0所有文件\0*.*\0\0'
    buf=c.create_unicode_buffer(32768)
    of.file=c.cast(buf,w.LPWSTR)
    of.limit=len(buf)
    of.folder=str(root)
    of.title='选择模型文件'
    of.flags=0x1000|0x800|8|4|0x80000
    if c.windll.comdlg32.GetOpenFileNameW(c.byref(of)):return buf.value
    if c.windll.comdlg32.CommDlgExtendedError():raise ValueError('系统文件选择框不可用')
    return ''
