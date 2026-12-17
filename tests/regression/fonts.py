import re, os, urllib.parse
import os
FS=os.environ.get("AR_FONTS","/home/claude/work/fonts/node_modules/@fontsource")
MAP={"IBM Plex Sans Arabic":"ibm-plex-sans-arabic","Montserrat":"montserrat","Cairo":"cairo","Amiri":"amiri"}
def css_for(url):
    q=urllib.parse.urlparse(url).query
    fams=urllib.parse.parse_qs(q).get("family",[])
    out=[]
    for f in fams:
        name,_,spec=f.partition(":")
        name=name.replace("+"," ")
        pkg=MAP.get(name)
        if not pkg: continue
        weights=["400"]
        if spec.startswith("wght@"): weights=spec[5:].split(";")
        for w in weights:
            p=f"{FS}/{pkg}/{w}.css"
            if not os.path.exists(p): continue
            css=open(p).read().replace("url(./files/",f"url(https://fonts.gstatic.com/local/{pkg}/files/")
            out.append(css)
    return "\n".join(out)
def install_routes(ctx):
    def gcss(route):
        route.fulfill(status=200, content_type="text/css", body=css_for(route.request.url), headers={"access-control-allow-origin":"*"})
    def gfile(route):
        u=urllib.parse.urlparse(route.request.url).path  # /local/pkg/files/x.woff2
        parts=u.split("/")
        p=f"{FS}/{parts[2]}/files/{parts[4]}"
        if os.path.exists(p):
            route.fulfill(status=200, body=open(p,"rb").read(), content_type="font/woff2" if p.endswith("2") else "font/woff", headers={"access-control-allow-origin":"*"})
        else: route.abort()
    ctx.route("https://fonts.googleapis.com/**", gcss)
    ctx.route("https://fonts.gstatic.com/**", gfile)
    ctx.route("https://cdn.jsdelivr.net/**", lambda r: r.abort())
