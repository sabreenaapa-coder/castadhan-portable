#!/bin/zsh
# Checks an X API key directly against X (costs about $0.01). The key is read
# hidden, used once, and never saved or printed.
read -rs "T?Paste the X key, then press Enter: "
echo
echo "Key length: ${#T}"
curl -s -H "Authorization: Bearer $T" "https://api.x.com/2/users/by/username/HaramainInfo"
echo
unset T
