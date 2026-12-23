# VideoHarvest
Get the best video and audio from YouTube, Vimeo, Rumble, Mediatheks and many more. Formerly YoutubeDownloader.

Version 1.7.0

![Download](https://github.com/kanehekili/YoutubeDownloader/releases/download/1.7.0/videoharvest1.7.0.tar)

The goal of VideoHarvest is the **best possible quality**: it fetches the best video and the best audio with yt-dlp and joins them with ffmpeg where necessary.

![Screenshot](./Yt.png)

### Features
* Downloads either video(with audio) or audio only from youtube, vimeo and other platforms by simply dragging the url from the browser to the list. 

* Videos from different sites (such as Youtube, Vimeo,Rumble and (German Broadcasting)Mediatheks can be downloaded.

* Press the "Download" button to download the list or single URLs.

* In addition an URL may be entered manually using the "plus" icon

* The URLs in the list can be saved and restored

* When downloading, the "Download" button becomes an "Interrupt" button, which enables you to stop the download while underway.

* Doubleclick on an downloaded entry will start playing it with the default audio/video player

* Via context menu entries can be removed, folders opened or files downloaded again(forced)

* Multi selection via "CRTL+A" 

* Can also be started via terminal with "videoharvest" (or "ytgui")

* Switch between single and palylist download

* Update the "yt-dl" backend by using the "circle" icon. This will check if a newer version is available - regardless if your DE provides its own binary.

### Settings
Clicking the "clogwheel" icon you may set the target directories for video and audio individually as well as the download quality and the audio format.

![Screenshot](./ytdialog.png)

There are 3 options for video quality:
* A MP4 container will lead mostly to a good result,but usually not the best
* MKV container can take literally any codec. Since youtube often uses webm container with vp9 and opus codecs this would be the choice for best quality
* The "auto" modus will not pass any merge requests to youtube-dl, so depending on the available data either MKV or webm container will be the output. 

There are 3 options for the audio format. They only apply to "Audio only" downloads - youtube stores audio as a separate stream, so no video is downloaded in any of these cases:
* mp3 is the default and plays on every device. Since youtube delivers opus or aac, ffmpeg has to convert it, which costs a bit of quality
* opus takes the original opus stream and only repacks it - nothing is re-encoded. Best quality at the smallest size, but plain mp3 players (mpg123 for example) cannot read it
* The "original" modus does not convert at all and keeps whatever youtube delivers, either a m4a or a webm file. ffmpeg is not needed here

Select the browser for downloading - Youtube enforces this.
* Youtube will hinder you - select the browser which you are using while dragging. Be sure that you are "logged in to youtube" - otherwise you will not be able to download.

### Change backend
If yt-dl is provided by your distro, you may not need to update it. However a local yt-dl version is provided -which can be activated by the "switcher" button next to the "Updater". The switcher button is not shown if no yt-dl has been provided by the distro - the internally provided python blob is used.


### Prerequisites
  * python3
  * python3-gi (debian) or python-gobject (Arch)
  * ffmpeg
  * js runtime - Arch gets deno via yt-dlp, debian derivates ship ancient ones, so the .deb brings its own quickjs


### Install on Arch or Manjaro
Search for "videoharvest" in pamac, yay or on AUR. If done by hand:
* Download PKGBUILD from https://aur.archlinux.org/packages/videoharvest/
* Open terminal and execute "makepkg -s"
* sudo pacman -U videoharvest.... 

### Install on Ubuntu 24.04 (Noble) or newer and Linux Mint equivalents
* (sudo apt-key adv --keyserver keyserver.ubuntu.com --recv-keys 10FA0B428C349916)
* sudo add-apt-repository ppa:jentiger-moratai/mediatools
* sudo apt update
* sudo apt install videoharvest


Below an exact description of dependent packages. 

### Prepare manual install on Debian
```
sudo apt install python3-gi gir1.2-gtk-3.0 ffmpeg
```
### Prepare manual install on Arch or Manjaro
```
sudo pacman -Syu python-gobject gtk3 ffmpeg
```

### Prepare manual install on Fedora
Fedora does not ship `ffmpeg` in its default repositories due to patent restrictions. The first command adds RPM Fusion, a third-party repository that provides it.
```
sudo dnf install https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-$(rpm -E %fedora).noarch.rpm https://mirrors.rpmfusion.org/nonfree/fedora/rpmfusion-nonfree-release-$(rpm -E %fedora).noarch.rpm
sudo dnf install python3-gobject gtk3 ffmpeg
```

### How to install(Manual)
* Download the videoharvest*.tar from the download link (see above)
* Unpack it and run the command  **sudo ./install.sh** in the unpacked folder.
* Install just copies a desktop file and some python scripts to /opt/ytdownloader
* ffmpeg will be installed if the packagemanager is recognized (thanks to @fischer-felix) , the additional python lib should be already installed

### Cloning this git
`src/FFMPEGTools.py` is not part of this repository. It is shared code whose master lives in my [VideoCut](https://github.com/kanehekili/VideoCut) project - keeping a single copy there is what stops the two from drifting apart. The build copies it in, so the released packages always contain it.

A fresh clone therefore has to get that file. Two ways:
* Check out VideoCut next to this project (same parent directory) - that is what the build expects:
```
cd ..
git clone https://github.com/kanehekili/VideoCut
```
* Or simply copy that one file into the sources:
```
cp ../VideoCut/src/FFMPEGTools.py src/
```

Then start the app with `python3 YtGui.py` from the `src` folder. Without that file Python stops with `ModuleNotFoundError: No module named 'FFMPEGTools'`.

Building the packages with `gradle build_all` always needs VideoCut next to this project - copying the single file is enough to run it, not to build it.

### Changes
 * 2026-12 Youtube Downloader is now called VideoHarvest, with a new app icon
 * 2026-12 Fixed missing texts on systems that are neither English nor German
 * 2026-12 Browser cookies force yt-dlp's web_embedded client, which embed restricted videos reject - excluding that client leaves no formats at all, so a failed cookie download now retries once without them
 * 2026-12 Interrupt keeps the progress bar and reports "Download interrupted" instead of a finished download
 * 2026-12 Retries are spaced 1-15s apart instead of firing within a second, so a stalling server gets time to recover; the JS challenge stack traces no longer reach the log
 * 2026-11 Fix youtube extraction: quickjs delivered for debian derivates, dropped the player client pinning, bundled yt-dlp is the default backend
 * 2026-11 Fix for Youtube API
 * 2026-08 Audio only: choose the target format - mp3 (default), opus or the original stream
 * 2026-07 Show postprocessing (merging/extracting) status and a final "all done" message in the status bar
 * 2026-06 Fixed YouTube downloads with updated player client arguments (web_embedded, web, tv)
 * 2026-06 Improved download status messages: "Merging video and audio", "Extracting audio", "Done"
 * 2026-06 Fixed misleading yt-dlp warning URL appearing in status bar
 * 2026-06 Fixed GTK deprecation warning for context menu items
 * 2025-12 Added JS as dependency, select if single file or playlist should be downloaded
 * 2025-08 Adapt playlists - replace broken GTK3 spinner
 * 2025-07 Use cookies for Youtube
 * 2024-09 fix youtube change for playlists 
 * 2024-04 yt-dlp delivered for arch, make it selectable
 * 2023-10 yt-dlp not delivered for arch, but is dependency
 * 2022-12 command is now ytgui 
 * 2022-10 Updated regex for new progress in yt-dlp  
 * 2022-05 Created deb version for jammy(Ubuntu 22.04) 
 * 2022-02 Update install.sh(thanks to @fischer-felix) + Deb improvements 
 * 2021-11 Prepare for debian .deb 
 * ...


 





 