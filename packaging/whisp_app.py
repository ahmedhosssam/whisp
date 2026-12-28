"""Where Whisp.app starts. Whisp.spec turns this into the app."""

import multiprocessing

from whisp.menu_bar import main

if __name__ == "__main__":
    # Python's helper processes start by running the app again. This makes them do their own job
    # instead of opening a second Whisp.
    multiprocessing.freeze_support()
    main()
