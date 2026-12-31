project(
    'zephyr',
    version: run_command(
        'sh',
        '-c', '''
        v=$(
            command -v zfr >/dev/null 2>&1 && zfr version 2>/dev/null || true
        )
        if [ -z "$v" ] && [ -f VERSION ]; then
            v=$(head -n1 VERSION | tr -d '\r')
            v=${v#v}
        fi
        if [ -z "$v" ]; then
            v="0.0.0" # FIXED TO 0.0.0, DO NOT MODIFY
        fi
        printf '%s' "$v"
        ''',
        check: false,
    ).stdout().strip(),
    license: 'AGPL-3.0-or-later',
)

project_author = 'Lenik'
project_email = 'zephyr@bodz.net'
project_year = 2026

asciidoctor = find_program('asciidoctor', required: true)
fs = import('fs')
perl = find_program('perl', required: true)

prefix = get_option('prefix')
bindir = prefix / get_option('bindir')
datadir = prefix / get_option('datadir')
mandir = prefix / get_option('mandir')
pkgdocdir = datadir / 'doc' / meson.project_name()

# Install helper module next to the executable so FindBin + lib RealBin works.
commons = custom_target(
    'Commons.pm',
    input: 'src/Commons.pm',
    output: 'Commons.pm',
    command: ['cp', '@INPUT@', '@OUTPUT@'],
    build_by_default: true,
    install: true,
    install_dir: bindir,
)

app_scripts = [
    'src/some_puff1.pl',
]

foreach script : app_scripts
    base = script.split('/')[-1]
    name = fs.stem(base)
    custom_target(
        name,
        input: script,
        output: name,
        command: [
            perl,
            '-e',
            'use File::Copy qw(copy); copy($ARGV[0], $ARGV[1]) or die $!; chmod 0755, $ARGV[1] or die $!',
            '@INPUT@',
            '@OUTPUT@',
        ],
        build_by_default: true,
        install: true,
        install_dir: bindir,
    )
endforeach

bash_files = [
    'some_puff1.bash',
]

foreach file : bash_files
    name = fs.stem(file)
    install_data(
        file,
        install_dir: datadir / 'bash-completion' / 'completions',
        rename: name,
    )
endforeach

install_data(
    [
        'LICENSE',
        'README.md',
        'README-zh_CN.md',
    ],
    install_dir: pkgdocdir,
)

custom_target(
    'some_puff1-man',
    input: 'man/some_puff1.adoc',
    output: 'some_puff1.1',
    command: [
        asciidoctor,
        '-b', 'manpage',
        '-a', 'project-version=' + meson.project_version(),
        '-a', 'project-year=@0@'.format(project_year),
        '-a', 'project-author=' + project_author,
        '-a', 'project-email=' + project_email,
        '-o', '@OUTPUT@',
        '@INPUT@',
    ],
    build_by_default: true,
    install: true,
    install_dir: mandir / 'man1',
)

zfr = find_program('zfr', required: false)
if zfr.found()
    run_target(
        'look',
        command: [
            zfr,
            'build',
            '--look',
            '-C', meson.project_source_root(),
            '-b', meson.project_build_root(),
        ],
    )
endif
