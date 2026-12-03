# Hello World — Maryam Aboumerhi

EECE 435 Lab 11. The program prints:

```
Hello, World from Maryam_Aboumerhi!
```

## Compile and run on Windows

```
C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /out:helloworld.exe helloworld.cs
helloworld.exe
```

## Compile and run on Linux

```
gcc -o helloworld helloworld.c
./helloworld
```

## Packages

`setup_lab11.bat` builds the packages from this folder.

- `helloworld.msi` is a WiX per-user installer. Feature `MainFeature` contains one component per file. The files are installed to `%LOCALAPPDATA%\HelloWorld_Maryam_Aboumerhi\`.
- `helloworld.deb` is a Debian package. `DEBIAN/control` holds the package name, version, architecture, and maintainer. The binary goes to `/usr/local/bin/helloworld`. The README, help file, and user guide go to `/usr/share/doc/helloworld/`.
- The RPM spec in `packaging/rpm/helloworld.spec` is optional. `%prep`, `%install`, and `%files` describe the metadata, the copy step, and the installed paths.

## Install

Windows:

```
msiexec /i helloworld.msi
%LOCALAPPDATA%\HelloWorld_Maryam_Aboumerhi\helloworld.exe
```

Debian, Ubuntu, or WSL:

```
sudo dpkg -i helloworld.deb
/usr/local/bin/helloworld
dpkg -l | grep helloworld
```
