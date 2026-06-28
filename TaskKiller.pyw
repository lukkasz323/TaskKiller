import subprocess
import sys
import ctypes
from PIL import Image, ImageDraw
import winreg, sys
from pathlib import Path
import threading

try:
    import keyboard
except ImportError:
    print("[ERROR] The 'keyboard' module is not installed.")
    print("  Run:  pip install keyboard")
    sys.exit(1)
try:
    import pystray
except ImportError:
    print("[ERROR] The 'pystray' module is not installed.")
    print("  Run:  pip install keyboard")
    sys.exit(1)


def get_focused_pid():
    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    pid = ctypes.c_ulong()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def kill_focused():
    pid = get_focused_pid()
    result = subprocess.run(
        ["taskkill", "/F", "/PID", str(pid)],
        capture_output=True, text=True
    )
    print(f"[OK] Killed PID {pid}" if result.returncode == 0 else f"[FAIL] {result.stderr.strip()}")


# def kill_by_name():
#     print(f"\n[ACTION] 'L' pressed — killing {PROCESS_NAME} ...")
#     result = subprocess.run(
#         ["taskkill", "/F", "/IM", PROCESS_NAME],
#         capture_output=True,
#         text=True,
#     )
#     if result.returncode == 0:
#         print(f"[OK]     {PROCESS_NAME} terminated successfully.")
#     else:
#         # taskkill returns 128 when the process was not found
#         if "not found" in result.stderr.lower() or result.returncode == 128:
#             print(f"[INFO]   {PROCESS_NAME} is not running.")
#         else:
#             print(f"[WARN]   taskkill returned code {result.returncode}: {result.stderr.strip()}")


def main():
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
    # PATH_PYTHONW   = str(Path(sys.executable).parent / "pythonw.exe")
    PATH_SCRIPT    = str(Path(sys.argv[0]).resolve())

    def _is_in_startup():
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_RUN_KEY, 0, winreg.KEY_READ)
            winreg.QueryValueEx(key, APP_NAME)
            return True
        except OSError:
            return False

    def _toggle_startup(icon, item):
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_RUN_KEY, 0, winreg.KEY_SET_VALUE)
        if _is_in_startup():
            winreg.DeleteValue(key, APP_NAME)
        else:
            # winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, f'"{PATH_PYTHONW}" "{PATH_SCRIPT}"')
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, f'"{PATH_SCRIPT}"')
        winreg.CloseKey(key)
        icon.update_menu()  # refreshes the checkmark
    
    exit_event = threading.Event()
    
    def _exit(icon, item):
        icon.stop()
        keyboard.unhook_all()
        exit_event.set()

    # Tray icon
    menu = pystray.Menu(
        # pystray.MenuItem(f"HOTKEY: [{HOTKEY}]", None, default=True, enabled=False),
        pystray.MenuItem(f"HOTKEY: [{HOTKEY_CODE}]", None, default=True, enabled=False),
        pystray.MenuItem("Start with Windows", _toggle_startup, checked=lambda item: _is_in_startup()),
        pystray.MenuItem("Exit", _exit),
    )

    def _make_icon():
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.ellipse([2, 2, 62, 62], fill=(0, 0, 0, 230))
        draw.line([16, 16, 48, 48], fill=(210, 45, 45), width=8)
        draw.line([48, 16, 16, 48], fill=(210, 45, 45), width=8)
        return img

    icon = pystray.Icon(APP_NAME, _make_icon(), APP_NAME, menu)
    icon.run_detached()  # detached, to not block the main thread

    # Keyboard
    # keyboard.add_hotkey(HOTKEY, kill_by_name, suppress=True)
    # keyboard.add_hotkey(HOTKEY, kill_focused, suppress=True)
    keyboard.on_press(lambda e: kill_focused() if e.scan_code == HOTKEY_CODE else None)
    
    print("[READY]  Listening for keypresses …\n")
    exit_event.wait()


if __name__ == "__main__":
    main()
