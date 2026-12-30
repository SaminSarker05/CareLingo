#!/usr/bin/env bash
# This project's own MongoDB: port 27018, data in .data/ (git-ignored).
cd "$(dirname "$0")/.." && mkdir -p .data/mongo
exec mongod --dbpath .data/mongo --port 27018 --bind_ip 127.0.0.1 --quiet --logpath .data/mongo.log --logappend
