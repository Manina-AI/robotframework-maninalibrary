"""Stands in for AppiumLibrary in the smoke suite: ``Open Application`` opens a fake phone."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fakes import FakeDriver  # noqa: E402


class AppiumLibrary(object):
    ROBOT_LIBRARY_SCOPE = "GLOBAL"

    def __init__(self):
        self.driver = None

    def open_application(self, remote_url, **caps):
        self.driver = FakeDriver(platform=caps.get("platformName", "Android"))

    def _current_application(self):
        if self.driver is None:
            raise RuntimeError("No application is open")
        return self.driver

    def taps_should_be(self, *expected):
        taps = [str(c[1]) for c in self.driver.calls if c[0] == "tap"]
        if taps != list(expected):
            raise AssertionError("taps {} != {}".format(taps, list(expected)))
