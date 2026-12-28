import importlib.util
print("docx2pdf", importlib.util.find_spec("docx2pdf") is not None)
print("win32com", importlib.util.find_spec("win32com") is not None)
print("fitz", importlib.util.find_spec("fitz") is not None)
