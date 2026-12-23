#!/bin/bash
# Bundled quickjs-ng release, static binary
VERSION=v0.18.0
wget https://github.com/quickjs-ng/quickjs/releases/download/$VERSION/qjs-linux-x86_64 -O qjs.new && mv qjs.new qjs || { rm -f qjs.new; exit 1; }
