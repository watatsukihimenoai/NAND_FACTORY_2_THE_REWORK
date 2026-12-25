
"""Application entry point for NAND Factory."""

from interface.app import NandFactoryApp


def main() -> None:
    app = NandFactoryApp()
    app.run()


if __name__ == "__main__":
    main()
