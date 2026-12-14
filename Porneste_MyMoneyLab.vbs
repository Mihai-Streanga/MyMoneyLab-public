' Porneste pagina locala MyMoneyLab pe portofoliul inventat (http://127.0.0.1:8795) si o deschide in browser.
'
' DE CE .vbs si nu .bat: un .bat lasa o fereastra neagra deschisa cat merge serverul, iar inchisa din greseala
' opreste serverul. `pyw` (nu `py`) si stilul 0: fara nicio fereastra de terminal.
'
' Serverul inchide singur ce a ramas de la pornirile vechi (serverul si taburile paginii) si deschide el
' browserul, cand asculta deja pe port (`src\mymoneylab\pagina.py`). Un port ocupat de alt program se spune
' intr-o caseta pe ecran.
'
' Textul e fara diacritice: wscript citeste fisierul in codarea ANSI.

Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

radacina = fso.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = radacina
shell.Environment("Process")("PYTHONPATH") = radacina & "\src"

shell.Run "pyw -m mymoneylab.pagina --sintetic", 0, False
