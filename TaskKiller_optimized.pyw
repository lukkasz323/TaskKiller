def get_focused_pid():
    import ctypes

    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    pid = ctypes.c_ulong()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def kill_focused():
    import ctypes

    pid = get_focused_pid()
    if pid == 0:
        print("[FAIL] No focused window PID found.")
        return

    kernel32 = ctypes.windll.kernel32
    PROCESS_TERMINATE = 0x0001
    handle = kernel32.OpenProcess(PROCESS_TERMINATE, False, pid)
    if not handle:
        print(f"[FAIL] OpenProcess failed: {kernel32.GetLastError()}")
        return

    success = kernel32.TerminateProcess(handle, 1)
    kernel32.CloseHandle(handle)
    if success:
        print(f"[OK] Killed PID {pid}")
    else:
        print(f"[FAIL] TerminateProcess failed: {kernel32.GetLastError()}")


def _on_hotkey(_event):
    kill_focused()


def main():
    from sys import exit as sys_exit, argv as sys_argv
    from threading import Event as threading_Event
    from winreg import OpenKey, CloseKey, QueryValueEx, SetValueEx, DeleteValue, HKEY_CURRENT_USER, KEY_READ, KEY_SET_VALUE, REG_SZ

    try:
        import keyboard
    except ImportError:
        print("[ERROR] The 'keyboard' module is not installed.")
        print("  Run:  pip install keyboard")
        sys_exit(1)
    try:
        import pystray
    except ImportError:
        print("[ERROR] The 'pystray' module is not installed.")
        print("  Run:  pip install pystray")
        sys_exit(1)
    
    
    APP_NAME = "TaskKiller"
    # PROCESS_NAME = "task.exe"
    HOTKEY = "subtract"
    HOTKEY_CODE = 74  # numpad minus
    
    print("=" * 50)
    print("  TaskKiller - running in background.")
    # print(f"  Press {HOTKEY}  ->  kill {PROCESS_NAME}")
    print(f"  Press {HOTKEY}  ->  kill focused task.")
    print("=" * 50)

    # Startup
    REGISTRY_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
    # PATH_PYTHONW   = os.path.abspath(os.path.join(os.path.dirname(sys.executable), "pythonw.exe"))

    def _is_in_startup():
        key = None
        try:
            key = OpenKey(HKEY_CURRENT_USER, REGISTRY_RUN_KEY, 0, KEY_READ)
            QueryValueEx(key, APP_NAME)
            return True
        except OSError:
            return False
        finally:
            if key is not None:
                CloseKey(key)

    def _toggle_startup(icon, item):
        from os.path import abspath

        PATH_SCRIPT = abspath(sys_argv[0])

        key = OpenKey(HKEY_CURRENT_USER, REGISTRY_RUN_KEY, 0, KEY_SET_VALUE)
        try:
            if _is_in_startup():
                DeleteValue(key, APP_NAME)
            else:
                # SetValueEx(key, APP_NAME, 0, REG_SZ, f'"{PATH_PYTHONW}" "{PATH_SCRIPT}"')
                SetValueEx(key, APP_NAME, 0, REG_SZ, f'"{PATH_SCRIPT}"')
        finally:
            CloseKey(key)
        icon.update_menu()  # refreshes the checkmark

    def _startup_checked(_item):
        return _is_in_startup()
    
    exit_event = threading_Event()
    
    def _exit(icon, item):
        icon.stop()
        keyboard.unhook_all()
        exit_event.set()

    # Tray icon
    menu = pystray.Menu(
        # pystray.MenuItem(f"HOTKEY: [{HOTKEY}]", None, default=True, enabled=False),
        pystray.MenuItem(f"HOTKEY: [{HOTKEY_CODE}]", None, default=True, enabled=False),
        pystray.MenuItem("Start with Windows", _toggle_startup, checked=_startup_checked),
        pystray.MenuItem("Exit", _exit),
    )

    def _make_icon():
        from PIL import Image, ImageDraw

        img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.ellipse([1, 1, 30, 30], fill=(0, 0, 0, 230))
        draw.line([8, 8, 24, 24], fill=(210, 45, 45), width=5)
        draw.line([24, 8, 8, 24], fill=(210, 45, 45), width=5)
        return img

    icon = pystray.Icon(APP_NAME, _make_icon(), APP_NAME, menu)
    icon.run_detached()  # detached, to not block the main thread

    # Keyboard
    keyboard.on_press_key(HOTKEY_CODE, _on_hotkey)

    print("[READY]  Listening for keypresses …\n")
    exit_event.wait()


if __name__ == "__main__":
    main()
