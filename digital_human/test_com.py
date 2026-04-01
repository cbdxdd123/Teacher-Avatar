import pythoncom
import win32com.client
import sys

try:
    pythoncom.CoInitialize()
    print("COM initialized")
    p = win32com.client.Dispatch("PowerPoint.Application")
    print(f"PowerPoint COM OK, Version: {p.Version}")
    p.Quit()
    pythoncom.CoUninitialize()
    print("Test passed!")
except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)