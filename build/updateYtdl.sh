#!/bin/bash
wget https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp -O yt-dlp.new && mv yt-dlp.new yt-dlp || { rm -f yt-dlp.new; exit 1; }
