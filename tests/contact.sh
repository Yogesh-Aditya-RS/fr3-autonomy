#!/bin/bash
set -eo pipefail
gz topic -l | grep '/sensor/touch/contact$' > log/contact_topics.txt
exec python3 tests/contact.py
