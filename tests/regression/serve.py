import http.server, socketserver, sys, os, threading
def start(root, port):
    os.chdir(root)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*a): pass
    socketserver.TCPServer.allow_reuse_address=True
    httpd=socketserver.TCPServer(("127.0.0.1",port),H)
    t=threading.Thread(target=httpd.serve_forever,daemon=True); t.start()
    return httpd
