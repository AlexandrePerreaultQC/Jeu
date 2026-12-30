"""Archive les modèles d'ici comme ../garder.py (mêmes arguments), en lui disant où sont leurs scripts : les titres et les textes suivent."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..')]

import garder  # noqa: E402

if __name__ == '__main__':
    garder.SHOPS = tuple(garder.SHOPS) + ('divers',)
    garder.main(sys.argv)
