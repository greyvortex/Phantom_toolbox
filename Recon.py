"""Backward-compatible entry point for the Phantom Recon CLI."""

from phantom import main


if __name__ == "__main__":
    raise SystemExit(main())