import sys
from auto import main as auto
from mix import main as mix
if len(sys.argv)>1 and sys.argv[1]=='edit':
    from edit import main
    del sys.argv[1]; main()
elif len(sys.argv)>1 and sys.argv[1]=='auto':
    del sys.argv[1]; auto()
else: mix()

