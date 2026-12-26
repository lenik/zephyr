# bash completion for zfr and related wrappers
# SPDX-License-Identifier: AGPL-3.0-or-later

_zfr_langs='antlr as bash bison c clib cobol cpp cpplib csharp d elixir erlang fortran gcc go haskell java kotlin lua nim ocaml pascal perl python ruby rust smalltalk swift typescript zig'
_zfr_cmds='create rename add remove about version lint lintsel izesel comments issues report ci shape dist build package lasterror ize i18n translate release publish detect help'


_zfr()
{
	local cur prev words cword
	_init_completion || return

	local cmd=
	local i
	for ((i = 1; i < cword; i++)); do
		case "${words[i]}" in
			create|rename|add|remove|about|version|lint|lintsel|izesel|comments|issues|report|ci|shape|dist|build|package|lasterror|ize|i18n|translate|release|publish|detect|help)
				cmd="${words[i]}"
				break
				;;
		esac
	done

	if [[ -z $cmd ]]; then
		if [[ $cur == -* ]]; then
			COMPREPLY=($(compgen -W '--help --version --chat --no-chat' -- "$cur"))
		else
			COMPREPLY=($(compgen -W "$_zfr_cmds" -- "$cur"))
		fi
		return
	fi

	case $cmd in
		create)
			case $prev in
				-l|--lang)
					COMPREPLY=($(compgen -W "$_zfr_langs" -- "$cur"))
					return
					;;
				-D|--distribution|-1|--init-version|-a|--author|-e|--email)
					COMPREPLY=()
					return
					;;
			esac
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-l --lang -D --distribution -1 --init-version -a --author -e --email --help' -- "$cur"))
				return
			fi
			# project name / optional puff names: prefer directories for project
			_filedir -d
			;;
		rename|add|remove)
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '--help' -- "$cur"))
				return
			fi
			_filedir
			;;
		about)
			case $prev in
				--color)
					COMPREPLY=($(compgen -W 'auto always never' -- "$cur"))
					return
					;;
			esac
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-d --debian -r --redhat --color --help' -- "$cur"))
			fi
			;;
		version)
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-g --git -c --changelog -r --rpm --help' -- "$cur"))
			fi
			;;
		lint)
			case $prev in
				--color)
					COMPREPLY=($(compgen -W 'auto always never' -- "$cur"))
					return
					;;
				-w|--warning|-e|--error)
					COMPREPLY=($(compgen -W 'note warn error' -- "$cur"))
					return
					;;
			esac
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-v --verbose -q --quiet -b --browse -w --warning -e --error --strict -i --info -I --no-info --chat --no-chat -u --uncheck -a --always -l --l10n-level -L --list-std -H --help-std --color --help' -- "$cur"))
			fi
			;;
		lintsel)
			;;
		izesel)
			case $prev in
				-C|--directory)
					_filedir -d
					return
					;;
			esac
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-C --directory --help' -- "$cur"))
			fi
			;;
		comments)
			case $prev in
				-C|--directory)
					_filedir -d
					return
					;;
			esac
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-C --directory -u --user -p --project -d --delete -q --quiet --help' -- "$cur"))
			fi
			;;
		issues)
			case $prev in
				-C|--directory)
					_filedir -d
					return
					;;
				-r|--repo|--state|--limit|-L|--label|-l|--search|-s|--body-file)
					COMPREPLY=()
					return
					;;
			esac
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-C --directory -r --repo --state -L --limit -l --label -s --search -t --title -b --body --body-file -n --dry-run --json -q --quiet --no-sync --chat --no-chat --help' -- "$cur"))
				return
			fi
			COMPREPLY=($(compgen -W 'list query search view show report close comment pending push pull' -- "$cur"))
			;;
		report)
			case $prev in
				-C|--directory)
					_filedir -d
					return
					;;
				-r|--repo|-t|--title|-b|--body|--body-file|-l|--label)
					COMPREPLY=()
					return
					;;
			esac
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-C --directory -r --repo -t --title -b --body --body-file -l --label -n --dry-run --json -q --quiet --no-sync --chat --no-chat --help' -- "$cur"))
			fi
			;;
		ci)
			case $prev in
				-C|--directory)
					_filedir -d
					return
					;;
				-L|--limit)
					COMPREPLY=()
					return
					;;
			esac
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-C --directory -L --limit --json -q --quiet --no-fetch --no-report --chat --no-chat --help' -- "$cur"))
				return
			fi
			COMPREPLY=($(compgen -W 'fetch status errors check pending close' -- "$cur"))
			;;
		shape)
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-b --bool -v --verbose --threshold --help' -- "$cur"))
			fi
			;;
		dist)
			case $prev in
				-o|--output|-b|--builddir)
					_filedir -d
					return
					;;
				-f|--format)
					COMPREPLY=($(compgen -W 'xz gz zip' -- "$cur"))
					return
					;;
			esac
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-o --output -b --builddir -f --format --rpm --allow-dirty --no-allow-dirty --tests --help' -- "$cur"))
			fi
			;;
		build)
			case $prev in
				-C|--chdir|-b|--builddir|-j|--job)
					COMPREPLY=()
					return
					;;
			esac
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-C --chdir -b --builddir -j --job -n --dry-run -v --verbose --detect-only --help' -- "$cur"))
			fi
			;;
		package)
			case $prev in
				-C|--chdir|-j|--job|-p|--dput-host|-B|--base-image|-s|--docker-server|--only)
					COMPREPLY=()
					return
					;;
			esac
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-C --chdir -j --job -u --upload -U --no-upload -p --dput-host -D --no-deb -Y --no-rpm --only -b --build-binary -n --no-pre-clean --unsigned -d --docker -B --base-image -s --docker-server --dry-run --detect-only --help' -- "$cur"))
			fi
			;;
		lasterror)
			case $prev in
				--replay)
					COMPREPLY=($(compgen -W 'deb rpm npm vsix mingw innosetup wix macos arch freebsd' -- "$cur"))
					return
					;;
			esac
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-f --failures -n --non-interactive -p --pager --replay --help' -- "$cur"))
			fi
			;;
		ize)
			case $prev in
				-l|--lang)
					COMPREPLY=($(compgen -W "$_zfr_langs" -- "$cur"))
					return
					;;
				--color)
					COMPREPLY=($(compgen -W 'auto always never' -- "$cur"))
					return
					;;
			esac
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-l --lang -m --mesonize --no-mesonize -n --dry-run -v --verbose -c --commit -a --author -u --uncheck -o --only -L --list-std -H --help-std --no-man --no-subst --color --help' -- "$cur"))
			fi
			;;
		i18n)
			case $prev in
				-d|--delete|-i|--insert|--domain|--localedir)
					COMPREPLY=()
					return
					;;
				--po-dir)
					_filedir -d
					return
					;;
				--stamp)
					_filedir
					return
					;;
			esac
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-a --all -d --delete -i --insert -b --build --po-dir --stamp --compile-mo --domain --install-derived --localedir -n --dry-run -f --force --help' -- "$cur"))
			fi
			;;
		translate)
			case $prev in
				-i|--import)
					_filedir
					return
					;;
				-l|--lang|-u|--update|-m|--match|-M|--match-cs|-s|--search|-S|--search-cs)
					COMPREPLY=()
					return
					;;
				-c|--color)
					COMPREPLY=($(compgen -W 'auto always never' -- "$cur"))
					return
					;;
			esac
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-i --import -l --lang -u --update -k --keys -m --match -M --match-cs -s --search -S --search-cs -E --entire -c --color --help' -- "$cur"))
			fi
			;;
		release)
			case $prev in
				-j|--job|-C|--chdir|-p|--dput-host|-B|--base-image|-s|--docker-server)
					COMPREPLY=()
					return
					;;
			esac
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-j --job -C --chdir -b --build-binary -n --no-pre-clean -u --upload --unsigned -p --dput-host -d --docker -B --base-image -s --docker-server -l --local -t --test -f --force -I --no-install -T --no-tag -U --no-upload -R --no-release -Y --no-rpm -D --no-deb -v --verbose -q --quiet --help' -- "$cur"))
			fi
			;;
		publish)
			case $prev in
				-j|--job|-C|--chdir|-p|--dput-host|-B|--base-image|-s|--docker-server)
					COMPREPLY=()
					return
					;;
			esac
			if [[ $cur == -* ]]; then
				COMPREPLY=($(compgen -W '-j --job -C --chdir -b --build-binary -n --no-pre-clean -u --upload --unsigned -p --dput-host -d --docker -B --base-image -s --docker-server -l --local -t --test -f --force -I --no-install -T --no-tag -U --no-upload -R --no-release -Y --no-rpm -D --no-deb -v --verbose -q --quiet --help' -- "$cur"))
			fi
			;;
		detect|help)
			COMPREPLY=()
			;;
	esac
}

_zfr_create()
{
	local cur prev words cword
	_init_completion || return

	case $prev in
		-l|--lang)
			COMPREPLY=($(compgen -W "$_zfr_langs" -- "$cur"))
			return
			;;
		-D|--distribution|-1|--init-version|-a|--author|-e|--email)
			COMPREPLY=()
			return
			;;
	esac
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-l --lang -D --distribution -1 --init-version -a --author -e --email --help' -- "$cur"))
		return
	fi
	_filedir -d
}

_zfr_rename()
{
	local cur prev words cword
	_init_completion || return
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '--help' -- "$cur"))
		return
	fi
	_filedir
}

_zfr_add()
{
	_zfr_rename
}

_zfr_remove()
{
	_zfr_rename
}

_zfr_about()
{
	local cur prev words cword
	_init_completion || return
	case $prev in
		--color)
			COMPREPLY=($(compgen -W 'auto always never' -- "$cur"))
			return
			;;
	esac
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-d --debian -r --redhat --color --help' -- "$cur"))
	fi
}

_zfr_version()
{
	local cur prev words cword
	_init_completion || return
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-g --git -c --changelog -r --rpm --help' -- "$cur"))
	fi
}

_zfr_lint()
{
	local cur prev words cword
	_init_completion || return
	case $prev in
		--color)
			COMPREPLY=($(compgen -W 'auto always never' -- "$cur"))
			return
			;;
		-w|--warning|-e|--error)
			COMPREPLY=($(compgen -W 'note warn error' -- "$cur"))
			return
			;;
	esac
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-v --verbose -q --quiet -b --browse -w --warning -e --error --strict -i --info -I --no-info --chat --no-chat -u --uncheck -a --always -l --l10n-level -L --list-std -H --help-std --color --help' -- "$cur"))
	fi
}

_zfr_dist()
{
	local cur prev words cword
	_init_completion || return
	case $prev in
		-o|--output|-b|--builddir)
			_filedir -d
			return
			;;
		-f|--format)
			COMPREPLY=($(compgen -W 'xz gz zip' -- "$cur"))
			return
			;;
	esac
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-o --output -b --builddir -f --format --rpm --allow-dirty --no-allow-dirty --tests --help' -- "$cur"))
	fi
}

complete -F _zfr zfr
complete -F _zfr_create zfr-create
complete -F _zfr_rename zfr-rename
complete -F _zfr_add zfr-add
complete -F _zfr_remove zfr-remove
complete -F _zfr_about zfr-about
complete -F _zfr_version zfr-version
complete -F _zfr_lint zfr-lint
complete -F _zfr_lintsel zfr-lintsel
complete -F _zfr_izesel zfr-izesel
complete -F _zfr_comments zfr-comments
complete -F _zfr_issues zfr-issues
complete -F _zfr_report zfr-report
complete -F _zfr_ci zfr-ci
complete -F _zfr_dist zfr-dist

_zfr_lintsel()
{
	local cur prev words cword
	_init_completion || return
	case $prev in
		-C|--directory)
			_filedir -d
			return
			;;
	esac
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-C --directory --help' -- "$cur"))
	fi
}

_zfr_comments()
{
	local cur prev words cword
	_init_completion || return
	case $prev in
		-C|--directory)
			_filedir -d
			return
			;;
	esac
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-C --directory -u --user -p --project -d --delete -q --quiet --help' -- "$cur"))
	fi
}

_zfr_issues()
{
	local cur prev words cword
	_init_completion || return
	case $prev in
		-C|--directory)
			_filedir -d
			return
			;;
		--state|--limit|-L|--label|-l|--search|-s|--body-file)
			COMPREPLY=()
			return
			;;
	esac
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-C --directory --state -L --limit -l --label -s --search -t --title -b --body --body-file -n --dry-run --json -q --quiet --no-sync --chat --no-chat --help' -- "$cur"))
		return
	fi
	COMPREPLY=($(compgen -W 'list query search view show report close comment pending' -- "$cur"))
}

_zfr_report()
{
	local cur prev words cword
	_init_completion || return
	case $prev in
		-C|--directory)
			_filedir -d
			return
			;;
		-t|--title|-b|--body|--body-file|-l|--label)
			COMPREPLY=()
			return
			;;
	esac
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-C --directory -t --title -b --body --body-file -l --label -n --dry-run --json -q --quiet --no-sync --chat --no-chat --help' -- "$cur"))
	fi
}

_zfr_ci()
{
	local cur prev words cword
	_init_completion || return
	case $prev in
		-C|--directory)
			_filedir -d
			return
			;;
		-L|--limit)
			COMPREPLY=()
			return
			;;
	esac
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-C --directory -L --limit --json -q --quiet --no-fetch --no-report --help' -- "$cur"))
		return
	fi
	COMPREPLY=($(compgen -W 'fetch status errors check pending close' -- "$cur"))
}

_zfr_shape()
{
	local cur prev words cword
	_init_completion || return
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-b --bool -v --verbose --threshold --help' -- "$cur"))
	fi
}

complete -F _zfr_shape zfr-shape

_zfr_ize()
{
	local cur prev words cword
	_init_completion || return
	case $prev in
		-l|--lang)
			COMPREPLY=($(compgen -W "$_zfr_langs" -- "$cur"))
			return
			;;
		--color)
			COMPREPLY=($(compgen -W 'auto always never' -- "$cur"))
			return
			;;
	esac
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-l --lang -m --mesonize --no-mesonize -n --dry-run -v --verbose -c --commit -a --author -u --uncheck -o --only -L --list-std -H --help-std --no-man --no-subst --color --help' -- "$cur"))
	fi
}

complete -F _zfr_ize zfr-ize

_zfr_i18n()
{
	local cur prev words cword
	_init_completion || return
	case $prev in
		-d|--delete|-i|--insert|--domain|--localedir)
			COMPREPLY=()
			return
			;;
		--po-dir)
			_filedir -d
			return
			;;
		--stamp)
			_filedir
			return
			;;
	esac
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-a --all -d --delete -i --insert -b --build --po-dir --stamp --compile-mo --domain --install-derived --localedir -n --dry-run -f --force --help' -- "$cur"))
	fi
}

complete -F _zfr_i18n zfr-i18n

_zfr_translate()
{
	local cur prev words cword
	_init_completion || return
	case $prev in
		-i|--import)
			_filedir
			return
			;;
		-l|--lang|-u|--update|-m|--match|-M|--match-cs|-s|--search|-S|--search-cs)
			COMPREPLY=()
			return
			;;
		-c|--color)
			COMPREPLY=($(compgen -W 'auto always never' -- "$cur"))
			return
			;;
	esac
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-i --import -l --lang -u --update -k --keys -m --match -M --match-cs -s --search -S --search-cs -E --entire -c --color --help' -- "$cur"))
	fi
}

complete -F _zfr_translate zfr-translate

_zfr_release()
{
	local cur prev words cword
	_init_completion || return
	case $prev in
		-j|--job|-C|--chdir|-p|--dput-host|-B|--base-image|-s|--docker-server)
			COMPREPLY=()
			return
			;;
	esac
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-j --job -C --chdir -b --build-binary -n --no-pre-clean -u --upload --unsigned -p --dput-host -d --docker -B --base-image -s --docker-server -l --local -t --test -f --force -I --no-install -T --no-tag -U --no-upload -R --no-release -Y --no-rpm -D --no-deb -v --verbose -q --quiet --help' -- "$cur"))
	fi
}

complete -F _zfr_release zfr-release

_zfr_publish()
{
	local cur prev words cword
	_init_completion || return
	case $prev in
		-j|--job|-C|--chdir|-p|--dput-host|-B|--base-image|-s|--docker-server)
			COMPREPLY=()
			return
			;;
	esac
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-j --job -C --chdir -b --build-binary -n --no-pre-clean -u --upload --unsigned -p --dput-host -d --docker -B --base-image -s --docker-server -l --local -t --test -f --force -I --no-install -T --no-tag -U --no-upload -R --no-release -Y --no-rpm -D --no-deb -v --verbose -q --quiet --help' -- "$cur"))
	fi
}

complete -F _zfr_publish zfr-publish

_zfr_build()
{
	local cur prev words cword
	_init_completion || return
	case $prev in
		-C|--chdir|-b|--builddir|-j|--job)
			COMPREPLY=()
			return
			;;
	esac
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-C --chdir -b --builddir -j --job -n --dry-run -v --verbose --detect-only --help' -- "$cur"))
	fi
}

complete -F _zfr_build zfr-build

_zfr_package()
{
	local cur prev words cword
	_init_completion || return
	case $prev in
		-C|--chdir|-j|--job|-p|--dput-host|-B|--base-image|-s|--docker-server|--only)
			COMPREPLY=()
			return
			;;
	esac
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-C --chdir -j --job -u --upload -U --no-upload -p --dput-host -D --no-deb -Y --no-rpm --only -b --build-binary -n --no-pre-clean --unsigned -d --docker -B --base-image -s --docker-server --dry-run --detect-only --help' -- "$cur"))
	fi
}

complete -F _zfr_package zfr-package

_zfr_lasterror()
{
	local cur prev words cword
	_init_completion || return
	case $prev in
		--replay)
			COMPREPLY=($(compgen -W 'deb rpm npm vsix mingw innosetup wix macos arch freebsd' -- "$cur"))
			return
			;;
	esac
	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-f --failures -n --non-interactive -p --pager --replay --help' -- "$cur"))
	fi
}

complete -F _zfr_lasterror zfr-lasterror
