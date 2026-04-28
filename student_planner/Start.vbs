' 大学学习规划 - 静默启动器
' 成功时无窗口，失败时弹出提示

Set fso = CreateObject("Scripting.FileSystemObject")
Set WshShell = CreateObject("WScript.Shell")

folder = fso.GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = folder

logFile = folder & "\start_error.log"

' 先删除旧日志
If fso.FileExists(logFile) Then
    fso.DeleteFile logFile
End If

' 用隐藏窗口启动 bat，并把错误捕获到日志
' 等待5秒让 Streamlit 启动
cmd = "cmd /c """ & folder & "\Start.bat"">""" & logFile & """ 2>&1"""

Set oExec = WshShell.Exec(cmd)

WScript.Sleep 5000

' 检查日志文件是否有错误内容
If fso.FileExists(logFile) Then
    Set f = fso.OpenTextFile(logFile, 1)
    logContent = ""
    Do While Not f.AtEndOfStream
        line = f.ReadLine
        logContent = logContent & line & vbCrLf
    Loop
    f.Close

    ' 如果有错误关键词
    If InStr(logContent, "错误") > 0 Or InStr(logContent, "Error") > 0 Or InStr(logContent, "找不到") > 0 Then
        MsgBox "启动遇到问题，请双击 Start.bat 查看详细错误信息。" & vbCrLf & vbCrLf & "常见原因：" & vbCrLf & "1. Python 未安装或未添加到 PATH" & vbCrLf & "2. 依赖未安装" & vbCrLf & vbCrLf & "日志: " & logContent, vbExclamation, "启动提示"
    End If
End If
