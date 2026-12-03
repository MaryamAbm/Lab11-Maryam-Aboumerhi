Name: helloworld
Version: 1.0
Release: 1%{?dist}
Summary: A simple Hello World application
License: GPL
Source0: %{name}-%{version}.tar.gz
BuildArch: x86_64

%description
A simple Hello World application.
Prints Hello, World from Maryam_Aboumerhi!

%prep
%setup -q

%install
mkdir -p %{buildroot}/usr/local/bin
mkdir -p %{buildroot}/usr/share/doc/helloworld
cp -a helloworld %{buildroot}/usr/local/bin/
cp -a README.md %{buildroot}/usr/share/doc/helloworld/
cp -a user_guide.txt %{buildroot}/usr/share/doc/helloworld/
cp -a help.txt %{buildroot}/usr/share/doc/helloworld/

%files
/usr/local/bin/helloworld
/usr/share/doc/helloworld/README.md
/usr/share/doc/helloworld/user_guide.txt
/usr/share/doc/helloworld/help.txt

%changelog
* Wed Nov 25 2026 Maryam Aboumerhi <mwa41@mail.aub.edu> - 1.0-1
- Initial package
