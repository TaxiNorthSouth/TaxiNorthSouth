import base64, json, os, subprocess
p = "/opt/taxi/web/test/driver.html"
s = open(p, encoding="utf-8").read()
lb, rb, bs = chr(91), chr(93), chr(92)
s = s.replace("v20", "v21").replace("replace(/[^d+]/g", "replace(" + lb + "^" + bs + "d+" + rb + "/g")
s = s.replace("replace(/D/g", "replace(/" + bs + "D/g").replace(")||)[1]", ")||" + lb + rb + ")" + lb + "1" + rb)
open(p, "w", encoding="utf-8").write(s)
print("HTML v21 OK")
