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
edit = ["long", "long", "java/lang/String", "kotlin/jvm/functions/Function2", "java/lang/Integer"]
forum = ["android/content/Context", "com/discord/widgets/chat/MessageManager", "long", "int",
         "java/lang/String", "com/discord/stores/StoreThreadDraft$ThreadDraftState",
         "com/discord/widgets/chat/MessageManager$AttachmentsRequest",
         "kotlin/jvm/functions/Function2", "kotlin/jvm/functions/Function2"]


def register(owner, method, params, callback):
    lines = [f"const-class v0, L{owner};", f"const/16 v4, {len(params)}", "new-array v4, v4, [Ljava/lang/Class;"]
    for index, name in enumerate(params):
        primitive = {"long": "Long", "int": "Integer"}.get(name)
        lines.extend([
            f"const/16 v5, {index}",
            f"sget-object v6, Ljava/lang/{primitive};->TYPE:Ljava/lang/Class;" if primitive
            else f"const-class v6, L{name};",
            "aput-object v6, v4, v5",
        ])
    return "\n".join(lines + [f'const-string v5, "{method}"', callback, ""])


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
    start = code.index('    const-string v5, "sendMessage"')
    callback = code[code.index("    invoke-virtual", start):code.index("    .line 64", start)]
    hooks = ("    iget-object v2, p0, Lcloudburst/plugins/textreplace/TextReplace;->patcher:Lcom/aliucord/api/PatcherAPI;\n"
             + register("com/discord/stores/StoreMessages", "sendMessage", types, callback)
             + register("com/discord/widgets/chat/MessageManager", "editMessage", edit, callback)
             + register("com/discord/widgets/forums/ForumPostCreateManager", "createForumPostWithMessage", forum, callback))
    change("    const-class v0, Lcom/discord/api/message/Message;", "    .line 115", hooks)
    start = code.index(".method private static final start$lambda-4")
    code = code[:start] + code[start:].replace(".locals 7", ".locals 8", 1)
    change("    aget-object v0, v0, v1", "    :try_end_0", """
    array-length v2, v0
    const/4 v7, 2
    const/4 v3, 5
    if-eq v2, v3, :first_send
    const/16 v3, 9
    if-ne v2, v3, :store
    const/4 v7, 4
    goto :first_send
    :store
    const/16 v2, 13
    aget-object v2, v0, v2
    if-eqz v2, :first_send
    return-void
    :first_send
    aget-object v1, v0, v7
    check-cast v1, Ljava/lang/String;
""")
    change("    iget-object v2, p0, Lcloudburst/plugins/textreplace/TextReplace;->textContentField:",
           "    :try_end_1", "    aput-object v1, v0, v7\n")
    change("    .end local v0    # \"messageContent\"", "    .end local v1", "")
    card = file.parent / "ui/ReplacerCard.smali"
    ui = card.read_text(encoding="utf8")
    for field in ("matchSent", "matchEmbeds"):
        pos = ui.index("->" + field + ":")
        begin = ui.index("    invoke-virtual {v1, v2}, Lcom/aliucord/widgets/LinearLayout;->addView", pos)
        ui = ui[:begin] + ui[ui.index("\n", begin):]
    card.write_text(ui, encoding="utf8")
    file.write_text(code, encoding="utf8")
    run([apktool, "b", root, "-o", Path(tmp)/"plugin.apk"], check=True)
    dex = (root/"build/apk/classes.dex").read_bytes()
    with ZipFile(original) as src:
        manifest = json.loads(src.read("manifest.json"))
    manifest["version"] = "1.0.11"
    manifest.pop("updateUrl", None)
    with ZipFile(output, "x") as dest:
        dest.writestr("manifest.json", json.dumps(manifest, indent=4))
        dest.writestr("classes.dex", dex)
