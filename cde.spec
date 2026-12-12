# Common Desktop Environment (CDE) RPM spec
#
# Configure with --prefix=/usr/dt (CDE's natural data namespace) and in
# %install relocate the FHS-relevant pieces (binaries, shared libraries,
# headers, man pages) into /usr/{bin,lib64,include,share/man}. The moved
# subdirs are replaced with compatibility symlinks under /usr/dt so the
# ~247 source files that hardcode /usr/dt/<...> paths keep resolving.
#
# Result for users:
#   - `which dtwm`, `man dtwm`, `ldconfig -p | grep DtSvc` all work
#   - `#include <Dt/Action.h>` works
#   - /usr/dt/{app-defaults,config,appconfig,infolib,share/{palettes,backdrops}}
#     remains as CDE's data namespace (not technically FHS-conventional but
#     unavoidable without massive source patching; documented in README.Fedora)
#   - /usr/dt/bin -> /usr/bin and /usr/dt/include -> /usr/include compat links

Name:           cde
# Snapshot of upstream master (2.5.3 + 274 commits):
#   59ec892a3e49fd4e3c533c7e295676965bb8928b, 2026-12-11
# build-srpm.sh archives whatever HEAD the --source-dir checkout is on, so
# check that commit out before building. Keep Version a literal string --
# build-srpm.sh parses it with awk.
Version:        2.5.3^20261211git59ec892a3
# Tarball / source directory name: the version with "^<date>git" collapsed
# to "-" (cde-2.5.3-59ec892a3). The caret must not appear in the build
# path -- dtdocbook's `instant` treats ^ as an escape in its translation
# specs and then fails to find programs/dtdocbook/tcl/docbook.tcl.
# build-srpm.sh derives the same name.
%global srcname %{name}-%(echo '%{version}' | sed 's/[^0-9.][0-9]*git/-/')
Release:        2%{?dist}
Summary:        Common Desktop Environment

License:        LGPL-2.0-or-later
URL:            https://sourceforge.net/projects/cdesktopenv/
Source0:        %{srcname}.tar.xz
Source1:        cde.pam
Source2:        dtlogin.service
Source3:        cde.desktop
Source4:        ld.so.conf-cde.conf
Source5:        README.Fedora
Source6:        rpc.cmsd.service

# The FHS migration (former Patches 0003-0008, 0010-0012, 0014) is upstream
# as of this snapshot, and former Patch 0002 (config.h stub for Motif's
# DisplayP.h) is superseded by upstream 2f78dd4cb. Only fixes that have not
# been upstreamed yet remain below.

# Application Manager entries (/usr/share/cde/appconfig/appmanager/.../Dtcalc
# etc.) must be executable for dtfile to treat them as actions. The upstream
# build copies programs/types/action (mode 0644) into each appmgr file and
# inherits the 0644 mode; without this dtfile opens them in dtpad instead of
# launching the action. Patches the appmgr.am template to chmod +x.
Patch12:        0013-appmgr-make-action-files-executable.patch
# Print Manager's (dtprintinfo) Help/About text pane should be white like every
# other CDE help viewer, but it inherits the desktop palette. The white help
# DisplayArea override lives in the shared Dt resources and is pulled into each
# app via #include "Dt" at the top of that app's app-defaults file. dtprintinfo
# has such a source app-defaults (programs/dtprintinfo/Dtprintinfo) but nothing
# builds or installs it -- it is missing from the app-defaults BUILT_SOURCES
# list -- so dtprintinfo loads no app-defaults, never #includes Dt, and its help
# pane falls back to the palette. (Upstream #197 misdiagnosed this as an
# XmDialogShell/TransientShell resource-scoping issue in Dt.ad; the shell is in
# fact XmDialogShell as in dtpad.) Fix wires Dtprintinfo into the app-defaults
# build with a string-free .tmsg per locale. SourceForge ticket #197.
Patch14:        0015-dtprintinfo-install-app-defaults.patch

# Build prerequisites: see configure.ac AC_CHECK_LIB / AC_PATH_PROG list
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  make
BuildRequires:  autoconf
BuildRequires:  automake
BuildRequires:  libtool
BuildRequires:  bison
BuildRequires:  flex
BuildRequires:  m4
BuildRequires:  perl-interpreter
BuildRequires:  ksh
BuildRequires:  ncompress
BuildRequires:  pkgconfig
BuildRequires:  motif-devel
BuildRequires:  libX11-devel
BuildRequires:  libXt-devel
BuildRequires:  libXmu-devel
BuildRequires:  libXinerama-devel
BuildRequires:  libXpm-devel
BuildRequires:  libXaw-devel
BuildRequires:  libXScrnSaver-devel
BuildRequires:  libXdmcp-devel
BuildRequires:  libXrender-devel
BuildRequires:  libXft-devel
BuildRequires:  libtirpc-devel
BuildRequires:  libutempter-devel
BuildRequires:  pam-devel
BuildRequires:  libjpeg-turbo-devel
BuildRequires:  lmdb-devel
BuildRequires:  tcl-devel
BuildRequires:  openssl-devel
BuildRequires:  rpcgen
BuildRequires:  libnsl2-devel
BuildRequires:  gettext-devel
BuildRequires:  bdftopcf
BuildRequires:  xorg-x11-fonts-misc
BuildRequires:  sessreg
# configure now requires xrdb (path is baked into the session scripts)
BuildRequires:  xrdb
BuildRequires:  xorg-x11-xbitmaps
# gencat is run under each target locale (LANG=de_DE.UTF-8 etc.); without
# the locale definitions in the build root it falls back to C, rejects every
# non-ASCII message ("invalid character: message ignored") and the
# dtprintinfo catalogue fails the build outright.
BuildRequires:  glibc-langpack-en
BuildRequires:  glibc-langpack-de
BuildRequires:  glibc-langpack-fr
BuildRequires:  glibc-langpack-es
BuildRequires:  glibc-langpack-it
BuildRequires:  glibc-langpack-ja
# onsgmls (only needed if building docs)
BuildRequires:  opensp
BuildRequires:  systemd-rpm-macros

# Runtime
Requires:       %{name}-libs%{?_isa} = %{version}-%{release}
Requires:       rpcbind
Requires:       ksh
Requires:       ncompress
# Some shipped scripts have `#!/usr/dt/bin/dtksh` shebangs. The actual binary
# is at /usr/bin/dtksh and /usr/dt/bin -> /usr/bin, but rpm's auto-Requires
# extractor doesn't follow that symlink, so advertise the path explicitly.
Provides:       /usr/dt/bin/dtksh
Requires:       sessreg
Requires:       xrdb
Requires:       xorg-x11-fonts-misc
# CDE fontaliases reference -adobe-{helvetica,times,courier}-*-iso8859-1
# bitmap PCFs. Fedora ships those families only as iso10646-1 by default;
# the ISO8859-1 re-encoded variants live in these subpackages, so pull
# them in explicitly. Without them, Motif text in dtinfo / dtfile / etc.
# renders as empty rectangles (no matching font for the requested XLFD).
Requires:       xorg-x11-fonts-ISO8859-1-100dpi
Requires:       xorg-x11-fonts-ISO8859-1-75dpi
# mkfontdir is invoked in %post to regenerate fonts.dir for the alias dirs.
Requires(post): xorg-x11-font-utils
Requires(post): /sbin/ldconfig
Requires(postun): /sbin/ldconfig

%description
The Common Desktop Environment, the classic UNIX desktop developed by a
collaboration of HP, IBM, Sun, DEC, SCO, Fujitsu and Hitachi, open-sourced
by The Open Group in 2012. This package provides the full CDE session
including the dtlogin display manager, dtwm window manager, dtsession,
and the standard CDE applications (dtfile, dtterm, dtmail, dtcalc, dtcm,
dtpad, dtstyle, dthelp, dtinfo, dticon, dtcreate, dtprintinfo, etc.).

%package libs
Summary:        Shared libraries for CDE
# CDE libs link against motif at runtime
Requires:       motif

%description libs
Shared libraries used by the Common Desktop Environment: DtSvc, DtWidget,
DtHelp, DtPrint, DtTerm, DtMrm, DtMmdb, DtSearch, DtXinerama, ToolTalk
(libtt), and CSA (calendaring/scheduling API).

%package devel
Summary:        Development files for CDE
Requires:       %{name}-libs%{?_isa} = %{version}-%{release}
Requires:       motif-devel

%description devel
Header files and library symlinks needed to build software against CDE
libraries (DtSvc, DtWidget, DtHelp, DtPrint, DtTerm, DtMrm, DtMmdb,
DtSearch, ToolTalk, CSA).

%package doc
Summary:        Documentation, online help and infolib for CDE
Requires:       %{name} = %{version}-%{release}

%description doc
User and programmer guides, dthelp volumes and dtinfo infolib content
for the Common Desktop Environment. (Not noarch — the infolib tree
contains the dtinfo_start helper binary.)

# ---- Locale subpackages (one per --enable-<lang>) ----

%package langpack-de
Summary:        German language support for CDE
BuildArch:      noarch
Requires:       %{name} = %{version}-%{release}
Supplements:    (%{name} and langpacks-de)
%description langpack-de
German (de_DE.UTF-8) localization for CDE.

%package langpack-fr
Summary:        French language support for CDE
BuildArch:      noarch
Requires:       %{name} = %{version}-%{release}
Supplements:    (%{name} and langpacks-fr)
%description langpack-fr
French (fr_FR.UTF-8) localization for CDE.

%package langpack-es
Summary:        Spanish language support for CDE
BuildArch:      noarch
Requires:       %{name} = %{version}-%{release}
Supplements:    (%{name} and langpacks-es)
%description langpack-es
Spanish (es_ES.UTF-8) localization for CDE.

%package langpack-it
Summary:        Italian language support for CDE
BuildArch:      noarch
Requires:       %{name} = %{version}-%{release}
Supplements:    (%{name} and langpacks-it)
%description langpack-it
Italian (it_IT.UTF-8) localization for CDE.

%package langpack-ja
Summary:        Japanese language support for CDE
BuildArch:      noarch
Requires:       %{name} = %{version}-%{release}
Supplements:    (%{name} and langpacks-ja)
%description langpack-ja
Japanese (ja_JP.UTF-8) localization for CDE.

# -----------------------------------------------------------------------------
%prep
%autosetup -n %{srcname} -p1


%build
./autogen.sh
# Full FHS layout. %configure forces bin/lib/include/man into the standard
# Fedora locations; the --with-cde-* flags steer CDE's arch-independent
# data namespace (including the factory-default config tree) into
# /usr/share/cde, administrator configuration into /etc/cde, runtime state
# into /var/lib/cde, internal helpers into /usr/libexec/cde.
export CFLAGS="%{optflags} -Wno-error -Wno-format-truncation -Wno-write-strings -Wno-unused-result -fno-strict-aliasing -fcommon"
export CXXFLAGS="$CFLAGS"
export LDFLAGS="%{?build_ldflags} -Wl,-z,notext"
%configure \
    --prefix=/usr \
    --sysconfdir=/etc \
    --localstatedir=/var \
    --with-pam-dir=/etc/pam.d \
    --with-cde-data-dir=%{_datadir}/cde \
    --with-cde-config-dir=%{_sysconfdir}/cde \
    --with-cde-state-dir=/var/lib/cde \
    --with-cde-libexec-dir=%{_libexecdir}/cde \
    --enable-german \
    --enable-french \
    --enable-spanish \
    --enable-italian \
    --enable-japanese
# Docs are built by default; --enable-docs is not needed.

%make_build

%install
%make_install

# Upstream installs the factory-default config tree (Xsession.d, dtlogin
# scripts, sys.dtprofile, per-locale defaults) read-only under
# $(CDE_DATA_TOP)/config = /usr/share/cde/config. /etc/cde/config is the
# administrator override directory; ship it empty.
install -d %{buildroot}%{_sysconfdir}/cde/config

# Xsession is CDE's per-login bootstrap script (modeled after
# /etc/gdm/Xsession). FHS-idiomatic location is /etc/<dm>/Xsession; move
# it from /usr/bin/Xsession to /etc/cde/Xsession and leave a /usr/bin
# symlink behind for backwards-compat with the path baked into dtlogin's
# compiled binary.
if [ -e %{buildroot}%{_bindir}/Xsession ]; then
    mv %{buildroot}%{_bindir}/Xsession %{buildroot}%{_sysconfdir}/cde/Xsession
    ln -s %{_sysconfdir}/cde/Xsession %{buildroot}%{_bindir}/Xsession
fi

# CDE upstream drops CONTRIBUTORS/COPYING/HISTORY/README straight under
# $(CDE_INSTALLATION_TOP). With --prefix=/usr that's root-level pollution
# at /usr/CONTRIBUTORS etc. We ship the docs via %doc/%license. Drop them.
# (KEEP /usr/copyright -- dthello reads it as the CDE splash-screen text;
# deleting it breaks the loading screen.)
rm -f %{buildroot}/usr/CONTRIBUTORS \
      %{buildroot}/usr/COPYING \
      %{buildroot}/usr/HISTORY \
      %{buildroot}/usr/README.md

# cde/doc/Makefile.am's install-data-hook creates /usr/man -> /usr/share/man
# (a relic of the /usr/dt layout where the symlink mapped /usr/dt/man into
# /usr/dt/share/man). Under FHS the destination is already /usr/share/man,
# so the symlink is pure pollution at /usr/man and confuses Fedora's
# brp-compress (it crawls into it and bails on permission errors).
rm -f %{buildroot}/usr/man

# Some .dt files embed shell commands inside sh -c '...' single quotes.
# tradcpp doesn't expand macros inside those quotes (it respects shell
# quoting), so CDE_INSTALLATION_TOP and XCOMM survive unsubstituted into
# the installed file. Post-process to fix.
for f in %{buildroot}%{_datadir}/cde/appconfig/types/*/*.dt; do
    [ -e "$f" ] && sed -i \
        -e 's|CDE_INSTALLATION_TOP/bin|%{_bindir}|g' \
        -e 's|CDE_INSTALLATION_TOP/|%{_datadir}/cde/|g' \
        -e 's|CDE_CONFIGURATION_TOP|%{_sysconfdir}/cde|g' \
        -e 's|CDE_LOGFILES_TOP|/var/lib/cde|g' \
        -e 's|XCOMM|#|g' \
        "$f"
done

# Tell the dynamic linker about /usr/lib64 (no-op; placeholder hook).
install -D -m 0644 %{SOURCE4} %{buildroot}%{_sysconfdir}/ld.so.conf.d/cde.conf

# systemd unit (display manager) and PAM file land in their FHS spots.
install -D -m 0644 %{SOURCE2} %{buildroot}%{_unitdir}/dtlogin.service
install -D -m 0644 %{SOURCE6} %{buildroot}%{_unitdir}/rpc.cmsd.service
install -D -m 0644 %{SOURCE1} %{buildroot}%{_sysconfdir}/pam.d/dtlogin
install -D -m 0644 %{SOURCE3} %{buildroot}%{_datadir}/xsessions/cde.desktop
install -D -m 0644 %{SOURCE5} %{buildroot}%{_docdir}/%{name}/README.Fedora

# Runtime state directories under /var/lib/cde
install -d %{buildroot}/var/lib/cde
install -d %{buildroot}/var/lib/cde/appconfig
install -d %{buildroot}/var/lib/cde/tmp

# /var/spool/calendar must be daemon:daemon mode 3777 (sgid + sticky).
# rpc.cmsd refuses to start if perms are wrong (it tries chown but fails
# as non-root). %attr in %files re-applies the ownership at install time.
install -d -m 3777 %{buildroot}/var/spool/calendar

# Drop libtool .la files (Fedora policy)
find %{buildroot} -name '*.la' -delete

# Rewrite CDE's font aliases to target adobe-{times,helvetica,courier}
# bitmap fonts (which Fedora actually ships, in xorg-x11-fonts-ISO8859-1-*)
# instead of -b&h-lucida-* (proprietary, not available in any Fedora repo).
# Without this, Motif text in dtinfo / dtfile / dtwm renders as empty
# rectangles because every alias target resolves to a missing font.
for f in %{buildroot}%{_sysconfdir}/cde/fontaliases/fonts.alias \
         %{buildroot}%{_datadir}/cde/fontaliases/fonts.alias; do
    [ -e "$f" ] && sed -i \
        -e 's/-b&h-lucidabright-/-adobe-times-/g' \
        -e 's/-b&h-lucidatypewriter-/-adobe-courier-/g' \
        -e 's/-b&h-lucida-/-adobe-helvetica-/g' "$f"
done

%post
/sbin/ldconfig
%systemd_post dtlogin.service rpc.cmsd.service
# Regenerate fonts.dir for both CDE alias directories so the X server
# picks them up. Both dirs are on the X font path via /etc/X11/fontpath.d.
for d in %{_sysconfdir}/cde/fontaliases %{_datadir}/cde/fontaliases; do
    [ -d "$d" ] && mkfontdir "$d" >/dev/null 2>&1 || :
done
# Getting-started reminder (visible during interactive dnf install).
if [ $1 -eq 1 ]; then
cat <<'EOF'

=================================================================
 Common Desktop Environment (CDE) installed.

 1. Make sure rpcbind is running (required for ToolTalk and dtcm):
        sudo systemctl enable --now rpcbind.service

 2. To use dtcm (Calendar Manager), also enable the calendar daemon:
        sudo systemctl enable --now rpc.cmsd.service

 3. To use dtlogin as the system display manager (replaces gdm):
        sudo systemctl disable gdm.service
        sudo systemctl enable  dtlogin.service
        sudo reboot

 4. To start a CDE session from startx instead, drop in ~/.xinitrc:
        exec /etc/cde/Xsession
    and (optionally) copy /usr/share/cde/config/sys.dtprofile to ~/.dtprofile.
    On the kmscon console (Fedora 45+) run it as:
        kmscon-launch-gui startx

 See /usr/share/doc/cde/README.Fedora for the full layout, font
 dependency notes, and troubleshooting tips.
=================================================================

EOF
fi

%preun
%systemd_preun dtlogin.service rpc.cmsd.service

%postun
/sbin/ldconfig
%systemd_postun_with_restart dtlogin.service rpc.cmsd.service

%post libs
/sbin/ldconfig

%postun libs
/sbin/ldconfig

# -----------------------------------------------------------------------------
%files
%license COPYING
%doc README.md HISTORY CONTRIBUTORS
%doc %{_docdir}/%{name}/README.Fedora
# Binaries, libexec, etc. — FHS standard locations.
# /usr/bin/Xsession is a symlink → /etc/cde/Xsession (which is the
# real file). FHS-idiomatic: matches /etc/gdm/Xsession convention.
%{_bindir}/*
# dtmail needs setgid mail so it can read /var/spool/mail/<user>.
# dtappgather needs setuid root for its per-user app-manager population.
# Upstream's install-exec-hook tries to set these via chgrp/chown but
# fails silently in unprivileged rpm builds, so re-apply the modes here.
%attr(2755, root, mail) %{_bindir}/dtmail
%attr(4755, root, root) %{_bindir}/dtappgather
# Splash-screen content displayed by dthello at session login.
/usr/copyright
# CDE man pages (dt*, tt*, dtinfo, dtdocbook, etc.) — installed by
# cde/doc/<LANG>/man/ when the doc subtree is built.
%{_mandir}/man1/*
%{_mandir}/man3/*
%{_mandir}/man4/*
%{_mandir}/man5/*
%{_mandir}/man6/*
%{_mandir}/man1m/*
%config(noreplace) %{_sysconfdir}/cde/Xsession
%dir %{_libdir}/cde
%{_libdir}/cde/dtdocbook
%dir %{_libexecdir}/cde
%{_libexecdir}/cde/dtdocbook
# CDE arch-independent data namespace at /usr/share/cde
%dir %{_datadir}/cde
%{_datadir}/cde/app-defaults
%{_datadir}/cde/appconfig
%{_datadir}/cde/backdrops
# Factory-default configuration (read-only; overrides go in /etc/cde/config)
%{_datadir}/cde/config
%{_datadir}/cde/dtdocbook
%{_datadir}/cde/dtksh
%{_datadir}/cde/fontaliases
# infolib is owned by the cde-doc subpackage
%{_datadir}/cde/palettes
# /usr/share/cde/share/{backdrops,palettes}/desc.<LANG> -- description files
# from a separate Makefile; the actual .pm/.bm and .dp data lives under the
# top-level backdrops/ and palettes/ dirs above.
%{_datadir}/cde/share
%dir %{_datadir}/cde/lib
%{_datadir}/cde/lib/nls
%exclude %{_datadir}/cde/config/de_DE.UTF-8
%exclude %{_datadir}/cde/config/fr_FR.UTF-8
%exclude %{_datadir}/cde/config/es_ES.UTF-8
%exclude %{_datadir}/cde/config/it_IT.UTF-8
%exclude %{_datadir}/cde/config/ja_JP.UTF-8
%exclude %{_datadir}/cde/app-defaults/de_DE.UTF-8
%exclude %{_datadir}/cde/app-defaults/fr_FR.UTF-8
%exclude %{_datadir}/cde/app-defaults/es_ES.UTF-8
%exclude %{_datadir}/cde/app-defaults/it_IT.UTF-8
%exclude %{_datadir}/cde/app-defaults/ja_JP.UTF-8
%exclude %{_datadir}/cde/appconfig/types/de_DE.UTF-8
%exclude %{_datadir}/cde/appconfig/types/fr_FR.UTF-8
%exclude %{_datadir}/cde/appconfig/types/es_ES.UTF-8
%exclude %{_datadir}/cde/appconfig/types/it_IT.UTF-8
%exclude %{_datadir}/cde/appconfig/types/ja_JP.UTF-8
%exclude %{_datadir}/cde/appconfig/appmanager/de_DE.UTF-8
%exclude %{_datadir}/cde/appconfig/appmanager/fr_FR.UTF-8
%exclude %{_datadir}/cde/appconfig/appmanager/es_ES.UTF-8
%exclude %{_datadir}/cde/appconfig/appmanager/it_IT.UTF-8
%exclude %{_datadir}/cde/appconfig/appmanager/ja_JP.UTF-8
%exclude %{_datadir}/cde/appconfig/icons/ja
%exclude %{_datadir}/cde/lib/nls/msg/de_DE.UTF-8
%exclude %{_datadir}/cde/lib/nls/msg/fr_FR.UTF-8
%exclude %{_datadir}/cde/lib/nls/msg/es_ES.UTF-8
%exclude %{_datadir}/cde/lib/nls/msg/it_IT.UTF-8
%exclude %{_datadir}/cde/lib/nls/msg/ja_JP.UTF-8
# Config under /etc/cde
%dir %{_sysconfdir}/cde
%dir %{_sysconfdir}/cde/config
%{_sysconfdir}/cde/fontaliases
# FHS integration files
%config(noreplace) %{_sysconfdir}/pam.d/dtlogin
%config(noreplace) %{_sysconfdir}/pam.d/dtsession
%{_sysconfdir}/ld.so.conf.d/cde.conf
%{_unitdir}/dtlogin.service
%{_unitdir}/rpc.cmsd.service
%{_datadir}/xsessions/cde.desktop
# Runtime state under /var/lib/cde (replaces /var/dt via --with-cde-state-dir)
%dir /var/lib/cde
%dir /var/lib/cde/appconfig
%dir /var/lib/cde/tmp
%attr(3777, daemon, daemon) %dir /var/spool/calendar

%files libs
%{_libdir}/lib*.so.*
%{_libdir}/lib*.so

%files devel
%{_includedir}/Dt
%{_includedir}/Tt
%{_includedir}/csa
%{_libdir}/lib*.a

%files doc
%{_datadir}/cde/infolib

%files langpack-de
%{_datadir}/cde/app-defaults/de_DE.UTF-8
%{_datadir}/cde/config/de_DE.UTF-8
%{_datadir}/cde/appconfig/types/de_DE.UTF-8
%{_datadir}/cde/appconfig/appmanager/de_DE.UTF-8
%{_datadir}/cde/lib/nls/msg/de_DE.UTF-8
%{_datadir}/cde/share/backdrops/desc.de_DE.UTF-8
%{_datadir}/cde/share/palettes/desc.de_DE.UTF-8

%files langpack-fr
%{_datadir}/cde/app-defaults/fr_FR.UTF-8
%{_datadir}/cde/config/fr_FR.UTF-8
%{_datadir}/cde/appconfig/types/fr_FR.UTF-8
%{_datadir}/cde/appconfig/appmanager/fr_FR.UTF-8
%{_datadir}/cde/lib/nls/msg/fr_FR.UTF-8
%{_datadir}/cde/share/backdrops/desc.fr_FR.UTF-8
%{_datadir}/cde/share/palettes/desc.fr_FR.UTF-8

%files langpack-es
%{_datadir}/cde/app-defaults/es_ES.UTF-8
%{_datadir}/cde/config/es_ES.UTF-8
%{_datadir}/cde/appconfig/types/es_ES.UTF-8
%{_datadir}/cde/appconfig/appmanager/es_ES.UTF-8
%{_datadir}/cde/lib/nls/msg/es_ES.UTF-8
%{_datadir}/cde/share/backdrops/desc.es_ES.UTF-8
%{_datadir}/cde/share/palettes/desc.es_ES.UTF-8

%files langpack-it
%{_datadir}/cde/app-defaults/it_IT.UTF-8
%{_datadir}/cde/config/it_IT.UTF-8
%{_datadir}/cde/appconfig/types/it_IT.UTF-8
%{_datadir}/cde/appconfig/appmanager/it_IT.UTF-8
%{_datadir}/cde/lib/nls/msg/it_IT.UTF-8
%{_datadir}/cde/share/backdrops/desc.it_IT.UTF-8
%{_datadir}/cde/share/palettes/desc.it_IT.UTF-8

%files langpack-ja
%{_datadir}/cde/app-defaults/ja_JP.UTF-8
%{_datadir}/cde/config/ja_JP.UTF-8
%{_datadir}/cde/appconfig/types/ja_JP.UTF-8
%{_datadir}/cde/appconfig/appmanager/ja_JP.UTF-8
%{_datadir}/cde/appconfig/icons/ja
%{_datadir}/cde/lib/nls/msg/ja_JP.UTF-8
%{_datadir}/cde/share/backdrops/desc.ja_JP.UTF-8
%{_datadir}/cde/share/palettes/desc.ja_JP.UTF-8

%changelog
* Sat Dec 12 2026 Trung Lê <8@tle.id.au> - 2.5.3^20261211git59ec892a3-2
- dtlogin.service: conflict with and order after kmsconvt@tty1.service so
  kmscon (the default console from Fedora 45) releases tty1 before X starts
- Document kmscon-launch-gui for starting CDE with startx from kmscon

* Sat Dec 12 2026 Trung Lê <8@tle.id.au> - 2.5.3^20261211git59ec892a3-1
- Rebase onto upstream master snapshot 59ec892a3
- Drop Patches 0003-0008, 0010-0012 and 0014 (FHS migration, upstreamed)
- Drop Patch 0002 (config.h stub; superseded by upstream 2f78dd4cb)
- Factory-default config tree moves from /etc/cde/config to
  /usr/share/cde/config, following upstream; /etc/cde/config is now an
  empty administrator override directory
- DtFuncs.dtsh moves from %%{_libdir}/dtksh to /usr/share/cde/dtksh

* Fri May 15 2026 Trung Lê <8@tle.id.au> - 2.5.3-1
- Initial Fedora packaging (--prefix=/usr/dt with FHS placement of
  binaries, libraries, headers and man pages under /usr/{bin,lib64,include,share/man}).
