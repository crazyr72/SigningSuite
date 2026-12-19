import sys
f = '/share/Container/caddy-config/Caddyfile'
lines = open(f).readlines()
lines[146] = '    header Content-Security-Policy \"default-src \\'self\\'; img-src \\'self\\' data:; style-src \\'self\\' \\'unsafe-inline\\'; script-src \\'self\\'; connect-src \\'self\\'; frame-ancestors \\'none\\';\\\\n\"\nopen(f, 'w').writelines(lines)
print('FIXED')