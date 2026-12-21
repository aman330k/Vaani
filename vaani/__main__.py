import sys

if len(sys.argv) > 1:
    from vaani.cli import main  # `python -m vaani file.wav ...` = file mode
else:
    from vaani.app import main  # `python -m vaani` = menu-bar app

sys.exit(main())
