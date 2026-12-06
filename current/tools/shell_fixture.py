"""Integrity-bound patched JS for localhost-only Playwright fixtures."""
import base64
import hashlib
import re

def fixture_shell(root, patched_app):
    html=(root/'index.html').read_text()
    digest=base64.b64encode(hashlib.sha384(patched_app.encode('utf-8')).digest()).decode('ascii')
    return re.sub(r'(src="js/app\.js\?[^"]+") integrity="[^"]+"',lambda m:m[1]+' integrity="sha384-'+digest+'"',html)
