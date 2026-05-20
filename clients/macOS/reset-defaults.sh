#!/bin/bash
domain=$(defaults domains | tr ',' '\n' | grep -i mayo | xargs)
if [ -z "$domain" ]; then
  echo "Mayo defaults domain not found — has the app been launched yet?" >&2
  exit 1
fi
defaults delete "$domain" setupNoteDismissed 2>/dev/null && echo "Reset setupNoteDismissed in $domain" || echo "setupNoteDismissed was not set in $domain"
