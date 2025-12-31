"""Browser utilities for Playwright setup."""
from playwright.sync_api import Playwright, BrowserContext
from pathlib import Path
from typing import Optional
import platform


def get_chrome_executable_path() -> Optional[str]:
    """
    Get the path to Google Chrome executable based on the operating system.
    
    Returns:
        Path to Chrome executable or None if not found
    """
    system = platform.system()
    
    if system == "Darwin":  # macOS
        chrome_paths = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ]
    elif system == "Windows":
        chrome_paths = [
            "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
            "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
        ]
    else:  # Linux
        chrome_paths = [
            "/usr/bin/google-chrome",
            "/usr/bin/google-chrome-stable",
            "/usr/bin/chromium",
            "/usr/bin/chromium-browser",
        ]
    
    for path in chrome_paths:
        if Path(path).exists():
            return path
    
    return None


def new_context(
    playwright: Playwright,
    user_agent: Optional[str] = None,
    headless: bool = True,
    user_data_dir: Optional[str] = None
) -> BrowserContext:
    """
    Create a new Playwright browser context using Google Chrome with separate user profile.
    
    Args:
        playwright: Playwright instance
        user_agent: Custom user agent string (optional)
        headless: Whether to run in headless mode
        user_data_dir: Custom user data directory for Chrome (creates separate profile)
        
    Returns:
        Browser context
    """
    if user_agent is None:
        user_agent = (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    
    # Get Chrome executable path
    chrome_executable = get_chrome_executable_path()
    
    # Set up user data directory (separate profile for this automation)
    if user_data_dir is None:
        user_data_dir = str(Path.home() / ".chrome-automation-profile")
    
    # Create user data directory if it doesn't exist
    Path(user_data_dir).mkdir(parents=True, exist_ok=True)
    
    # Launch options (without user-data-dir in args - use persistent context instead)
    launch_args = [
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-blink-features=AutomationControlled",
        "--disable-dev-shm-usage",
    ]
    
    # Use Chrome executable if found, otherwise fall back to Chromium
    if chrome_executable:
        # Use Chrome via executable_path
        try:
            # Use launch_persistent_context for separate user profile
            context = playwright.chromium.launch_persistent_context(
                user_data_dir=user_data_dir,
                executable_path=chrome_executable,
                headless=headless,
                args=launch_args,
                user_agent=user_agent,
                viewport={"width": 1920, "height": 1080}
            )
            return context
        except Exception:
            # If that fails, try channel approach
            try:
                context = playwright.chromium.launch_persistent_context(
                    user_data_dir=user_data_dir,
                    channel="chrome",
                    headless=headless,
                    args=launch_args,
                    user_agent=user_agent,
                    viewport={"width": 1920, "height": 1080}
                )
                return context
            except Exception:
                # Fallback: regular launch without persistent context
                browser = playwright.chromium.launch(
                    executable_path=chrome_executable,
                    headless=headless,
                    args=launch_args
                )
                context = browser.new_context(
                    user_agent=user_agent,
                    viewport={"width": 1920, "height": 1080}
                )
                return context
    else:
        # Fallback to Playwright's Chromium with persistent context
        try:
            context = playwright.chromium.launch_persistent_context(
                user_data_dir=user_data_dir,
                headless=headless,
                args=launch_args,
                user_agent=user_agent,
                viewport={"width": 1920, "height": 1080}
            )
            return context
        except Exception:
            # Final fallback: regular launch
            browser = playwright.chromium.launch(
                headless=headless,
                args=launch_args
            )
            context = browser.new_context(
                user_agent=user_agent,
                viewport={"width": 1920, "height": 1080}
            )
            return context

