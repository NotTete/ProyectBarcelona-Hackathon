#!/usr/bin/env python3
"""Entry point for CALA Hackathon Portfolio Manager."""

from src.tui import PortfolioApp

if __name__ == "__main__":
    app = PortfolioApp()
    app.run()
