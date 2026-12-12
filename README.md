cde-rpm — Fedora packaging for the Common Desktop Environment
==============================================================

This repo holds the RPM spec, helper sources, patches, and a build
driver for packaging the Common Desktop Environment (CDE) on Fedora.
The upstream source tree lives separately at
https://sourceforge.net/projects/cdesktopenv/ (or the git mirror).

Layout
------

    cde.spec                        # main RPM spec (8 subpackages)
    cde.pam                         # /etc/pam.d/dtlogin
    dtlogin.service                 # systemd unit (display-manager.service alias)
    rpc.cmsd.service                # systemd unit for the Calendar Manager RPC daemon
    cde.desktop                     # /usr/share/xsessions/ entry
    ld.so.conf-cde.conf             # placeholder ld.so.conf.d hook
    README.Fedora                   # installed in the doc subpackage
    0013-appmgr-make-action-files-executable.patch
    0015-dtprintinfo-install-app-defaults.patch
    build-srpm.sh                   # SRPM/RPM build driver

Subpackages produced
--------------------

    cde                  -- session, dtlogin, dtwm, all dt* programs
    cde-libs             -- shared libraries (DtSvc, DtWidget, DtHelp,
                            DtPrint, DtTerm, DtMrm, DtMmdb, DtSearch,
                            DtXinerama, ToolTalk, CSA)
    cde-devel            -- headers + static libraries
    cde-doc              -- dtinfo infolib (not noarch -- ships dtinfo_start)
    cde-langpack-{de,fr,es,it,ja}
                         -- per-locale data (noarch)

Filesystem layout
-----------------

The package follows FHS throughout — there is no `/usr/dt` namespace
anymore. CDE's content is split across the standard Fedora locations
plus a small set of CDE-owned subdirs under `/usr/share/cde`,
`/etc/cde`, `/var/lib/cde`, and `/usr/libexec/cde`:

    /usr/bin/dt*                    binaries
    /usr/bin/Xsession               symlink -> /etc/cde/Xsession
    /usr/lib64/libDt*.so*           shared libraries
    /usr/lib64/libtt*.so*           ToolTalk libraries
    /usr/lib64/cde/                 CDE-internal helpers
    /usr/libexec/cde/               CDE-internal libexec helpers
    /usr/include/{Dt,Tt,csa}/       development headers
    /usr/share/man/man{1,3,4,5,6}/  manual pages
    /usr/share/cde/                 arch-independent data
        app-defaults/               X resource defaults per locale
        appconfig/                  types, icons, help, appmanager
        backdrops/, palettes/       desktop visuals
        infolib/                    dtinfo content
        lib/nls/                    X/Open NLS message catalogues
        fontaliases/                CDE -> X11 font alias table
        config/                     factory defaults: Xsession.d, dtlogin
                                    scripts, sys.dtprofile (read-only)
        dtksh/                      DtFuncs.dtsh
    /etc/cde/
        Xsession                    per-login bootstrap (the real file)
        config/                     administrator overrides (ships empty)
        fontaliases/                same alias table, different fontpath entry
    /etc/pam.d/{dtlogin,dtsession}  PAM configuration
    /var/lib/cde/                   runtime state (replaces /var/dt)
    /var/spool/calendar             rpc.cmsd data, mode 3777 daemon:daemon
    /usr/lib/systemd/system/{dtlogin,rpc.cmsd}.service
    /usr/share/xsessions/cde.desktop

The FHS migration started as patches in this repo and is now upstream —
the source originally hardcoded `/usr/dt`, `/etc/dt`, and `/var/dt`
throughout. See README.Fedora for the user-facing summary.

Building
--------

You need a checkout of the CDE source tree separately:

    git clone https://github.com/.../cdesktopenv-code   # or SF mirror

Then from this repo:

    ./build-srpm.sh --source-dir /path/to/cdesktopenv-code/cde \
                    --installdeps --rpm

Options:
    --source-dir DIR   path to cdesktopenv-code/cde (required)
    --installdeps      run `sudo dnf builddep` first
    --rpm              build binary RPMs (default: SRPM only)

For a snapshot version the script checks that the source tree is on the
commit named in the spec, then runs `git archive HEAD | xz` to produce
the source tarball. For a plain release version it tries `make dist`
first and falls back to `git archive`.

Starting a CDE session
----------------------

There are two ways to log into CDE on Fedora. Before either, make sure
rpcbind is running (ToolTalk and the calendar daemon need it):

    sudo systemctl enable --now rpcbind.service
    sudo systemctl enable --now rpc.cmsd.service   # only if you use dtcm

### Option 1: `startx` from a TTY (no display manager change needed)

Drop in a `~/.xinitrc` that hands control to CDE's session bootstrap:

    cat > ~/.xinitrc <<'EOF'
    #!/bin/sh
    exec /etc/cde/Xsession
    EOF
    chmod +x ~/.xinitrc

If you don't already have one, copy CDE's user profile template:

    cp /usr/share/cde/config/sys.dtprofile ~/.dtprofile

Then from a text console:

    startx

On Fedora 45 and later the text console is kmscon rather than the kernel
console, and a bare `startx` does not work there: kmscon keeps the GPU
(DRM master) until it is told to let go. Use the wrapper kmscon ships:

    kmscon-launch-gui startx

It asks kmscon to release the GPU, runs `startx`, and takes the console
back when the session ends. On a kernel console (`tty` prints `/dev/ttyN`
rather than `/dev/pts/N`) plain `startx` is still the right command. If
you'd rather keep one classic console around for this:

    sudo systemctl mask kmsconvt@tty5
    sudo systemctl enable --now getty@tty5      # then Ctrl+Alt+F5

`Xsession` performs the same bootstrap dtlogin would (sets `LANG`,
sources `~/.dtprofile`, applies X resources, starts ToolTalk) and then
execs `dtsession`, the actual session manager. Errors land in
`~/.xsession-errors` and `/var/lib/cde/Xerrors`.

### Option 2: `dtlogin` as the system display manager

This replaces gdm/sddm with CDE's own login screen. Reboot required.

    systemctl status dtlogin                 # currently disabled
    sudo systemctl disable gdm.service       # or sddm/lightdm
    sudo systemctl enable dtlogin.service
    sudo reboot

The package installs `/usr/lib/systemd/system/dtlogin.service` aliased
as `display-manager.service`, so only one display manager can be
enabled at a time. Logs go to `/var/lib/cde/`.

To go back to gdm:

    sudo systemctl disable dtlogin.service
    sudo systemctl enable gdm.service
    sudo reboot

Patches
-------

The spec tracks an upstream master snapshot (the commit is named in the
`Version:` line of `cde.spec`; `build-srpm.sh` refuses to build from any
other checkout). The FHS migration that used to be carried here as
Patches 0003–0008, 0010–0012 and 0014 is upstream as of that snapshot,
and Patch 0002 (the `config.h` stub for Motif's `DisplayP.h`) was
superseded by upstream commit 2f78dd4cb. Two patches remain:

  * **0013** -- make Application Manager action files executable. The
    upstream build copies `programs/types/action` (mode 0644) into
    each appmgr entry (e.g. `Desktop_Apps/Dtcalc`), and dtfile only
    treats the file as an action if the execute bit is set; without
    this, double-click opens it in dtpad instead of launching the
    action. Adds `chmod +x` to the build rule in
    `programs/localized/templates/appmgr.am`, and prepends a
    `#!/bin/sh` shebang to `programs/types/action` so Fedora's
    `brp-mangle-shebangs` doesn't strip the exec bit back off during
    rpm packaging.
  * **0015** -- wire `programs/dtprintinfo/Dtprintinfo` into the
    app-defaults build (with a string-free `.tmsg` per locale) so
    Print Manager actually loads its app-defaults, `#include`s the
    shared `Dt` resources, and gets the white Help/About pane like
    every other CDE help viewer. SourceForge ticket #197.
