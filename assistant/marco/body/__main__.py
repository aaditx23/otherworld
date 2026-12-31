import sys

if sys.version_info < (3, 12):
    sys.exit("This needs Python 3.12 or later. This computer runs " + sys.version.split()[0] + ".")

from body.doctor.commands import main

main()
