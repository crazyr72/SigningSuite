#!/bin/sh
F="/etc/pihole/pihole.toml"

if grep -q "sign.fergusons.club" "$F"; then
  echo "ALREADY_PRESENT"
  exit 0
fi

awk '
/vehicle\.fergusons\.club"$/ {
    printf "%s,\n", $0
    print "    \"192.168.1.235 sign.fergusons.club\""
    next
}
{ print }
' "$F" > /tmp/pihole.toml.new && mv /tmp/pihole.toml.new "$F"

echo "DONE"
grep -n "fergusons" "$F"