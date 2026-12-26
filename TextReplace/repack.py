"""Reproduce the outgoing hook on Cloudburst's published DEX with Apktool 3.0.2."""
from hashlib import sha256
import json
from pathlib import Path
from shutil import which
from subprocess import run
from sys import argv
from tempfile import TemporaryDirectory
from zipfile import ZipFile

original, output = map(Path, argv[1:])
if sha256(original.read_bytes()).hexdigest() != "3b1d0162db4249f8fa54fe935a31119e43c54c3de4b07463f89bf500496489a4":
    raise ValueError("Expected the original TextReplace 1.0.10 zip")
types = [
    "long", "com/discord/models/user/User", "java/lang/String",
    "java/util/List", "java/util/List", "java/util/List",
    "com/discord/api/message/MessageReference",
    "com/discord/api/message/allowedmentions/MessageAllowedMentions",
    "com/discord/api/application/Application", "com/discord/api/activity/Activity",
    "com/discord/api/message/activity/MessageActivity", "java/lang/Long",
    "java/lang/Long", "java/lang/Integer",
    "com/discord/utilities/captcha/CaptchaHelper$CaptchaPayload",
]
signature = ["const/16 v4, 15", "new-array v4, v4, [Ljava/lang/Class;"]
for index, name in enumerate(types):
    signature.extend([
        f"const/16 v5, {index}",
        "sget-object v6, Ljava/lang/Long;->TYPE:Ljava/lang/Class;" if name == "long"
        else f"const-class v6, L{name};",
        "aput-object v6, v4, v5",
    ])

with TemporaryDirectory() as tmp:
    root = Path(tmp) / "decoded"
    apktool = which("apktool")
    run([apktool, "d", "-r", original, "-o", root], check=True)
    file = root / "smali/cloudburst/plugins/textreplace/TextReplace.smali"
    code = file.read_text(encoding="utf8")

    def change(start, end, replacement):
        global code
        first = code.index(start)
        code = code[:first] + replacement + code[code.index(end, first):]

    change("    const-class v0, Lcom/discord/widgets/chat/MessageContent;", "    .line 31", "")
    change("    const-class v0, Lcom/discord/widgets/chat/input/ChatInputViewModel;",
           "    .line 64", "    const-class v0, Lcom/discord/stores/StoreMessages;\n")
    change("    const/4 v4, 0x6", '    const-string v5, "sendMessage"', "\n".join(signature)+"\n")
    change("    aget-object v0, v0, v1", "    :try_end_0", """
    const/16 v2, 13
    aget-object v2, v0, v2
    if-eqz v2, :first_send
    return-void
    :first_send
    aget-object v1, v0, v1
    check-cast v1, Ljava/lang/String;
""")
    change("    iget-object v2, p0, Lcloudburst/plugins/textreplace/TextReplace;->textContentField:",
           "    :try_end_1", "    const/4 v2, 2\n    aput-object v1, v0, v2\n")
    change("    .end local v0    # \"messageContent\"", "    .end local v1", "")
    file.write_text(code, encoding="utf8")
    run([apktool, "b", root, "-o", Path(tmp)/"plugin.apk"], check=True)
    dex = (root/"build/apk/classes.dex").read_bytes()
    with ZipFile(original) as src:
        manifest = json.loads(src.read("manifest.json"))
    manifest["version"] = "1.0.11"
    with ZipFile(output, "x") as dest:
        dest.writestr("manifest.json", json.dumps(manifest, indent=4))
        dest.writestr("classes.dex", dex)
