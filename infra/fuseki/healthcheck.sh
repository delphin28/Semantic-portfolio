#!/usr/bin/env bash
set -euo pipefail
exec 3<>/dev/tcp/127.0.0.1/3030
printf 'GET /$/ping HTTP/1.0\r\nHost: localhost\r\n\r\n' >&3
read -r response <&3
[[ "$response" == *" 200 "* ]]
