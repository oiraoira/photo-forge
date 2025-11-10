#!/usr/bin/env python
"""Copy camera raw, jpg and tif files into date-stamped directories.

Example:
    python mdcopy.py f:\\ e:\\nikon
    python mdcopy.py /media/alice/sdcard /media/alice/2025

"""

# standard
import sys
import argparse
import pathlib
import logging
import importlib.resources
import datetime
import re
import collections


# third party
import yaml
from rich import print
from rich.text import Text
from rich.tree import Tree
from rich.prompt import Confirm
from rich.progress import track
from rich.logging import RichHandler

# Directory information
DInfo = collections.namedtuple("DInfo", "old,new")

# Location of yaml with known raw files extensions
FILES_EXT = importlib.resources.files("photo_forge") / "files_ext.yaml"

# Logger
LOG = logging.getLogger("mdcopy")


def known_ext() -> list[str]:
    """List extensions of the raw photo files.

    Args:
        None

    Returns:
        list of strings ['.nef', '.dng', ... ]
    """
    ret: list[str] = []

    with FILES_EXT.open("r") as fin:
        ext_data = yaml.safe_load(fin)

    for ref in ext_data.get(
        "raw_extensions_by_manufacturer", {"manufacturer": {"extensions": []}}
    ).values():
        ret.extend(ref["extensions"])

    return ret


def mdate(fpath: pathlib.Path) -> str:
    """Return string with the date of file modification."""
    mtime = fpath.stat().st_mtime
    ret = datetime.datetime.fromtimestamp(mtime).date()
    return str(ret)


def mdate_ext_files(src: pathlib.Path) -> dict[str, list[pathlib.Path]]:
    """Mapping of modification date (str) to camera files.

    Args:
        src: top level directory with files

    Returns:
        mapping of modification date to list of files
    """
    ext = known_ext()
    ext.extend([".jpg", ".jpeg", ".tif", ".tiff"])  # also find these

    # search for dot followed by one of ext at the end
    ext_regex = re.compile(
        r"(?i)\.(" + ("".join(ext).replace(".", "|").lower())[1:] + r")$"
    )

    def has_ext(fpath: pathlib.Path | str) -> bool:
        """True if fpath ends with one of the defined extensions."""
        ext_group = ext_regex.search(str(fpath).lower())
        return ext_group is not None

    ret = collections.defaultdict(list)

    # scan the path
    for fpath in pathlib.Path(src).glob("**/*"):
        if has_ext(fpath):
            ret[mdate(fpath)].append(fpath)

    return ret


def tree_dinfo(loc: pathlib.Path | str, dinfo: dict[str, DInfo]) -> Tree:
    """Instance of rich Tree with rendering of the directory information.

    Args:
        loc: Top level directory
        dinfo: dict with dates (str) as keys and new/old files count

    Returns:
        Instance or rich Tree
    """
    ret = Tree(f"dir: [link file://{loc}]{loc}")
    for sub in sorted(dinfo.keys()):
        info = dinfo[sub]
        sub_entry = Text(sub, "green" if info.new == 0 else "red")
        sub_entry.append(" \U0001f4f7")  # camera icon
        sub_entry.append(" [")
        sub_entry.append(f"{info.old}", "orange")
        if info.new > 0:
            sub_entry.append(f" +{info.new}", "red")
        sub_entry.append("] ")
        ret.add(sub_entry)
    return ret


def main(args: argparse.Namespace) -> None:
    """Scans source and destiantion dirs and asks permission to copy.

    Args:
        args:  Parsed command line arguments

    Returns:
        None
    """

    src = mdate_ext_files(args.source)
    src_info: dict[str, DInfo] = {}
    dst_info: dict[str, DInfo] = {}

    # scan destination for exiting files
    total_new = 0
    for sub in src.keys():
        src_info[sub] = DInfo(len(src[sub]), 0)
        # destination directory
        dst_sub = pathlib.Path(args.destination) / sub

        if dst_sub.exists():
            # files in the exiting dir
            fdst = set(f.name for f in dst_sub.glob("*"))
            fsrc = set(f.name for f in src[sub])
            dst_info[sub] = DInfo(len(fsrc & fdst), len(fsrc - fdst))
        else:
            dst_info[sub] = DInfo(0, len(src[sub]))

        total_new += dst_info[sub].new

    # render source and destination trees
    src_tree = tree_dinfo(args.source, src_info)
    dst_tree = tree_dinfo(args.destination, dst_info)
    print(src_tree)
    print(dst_tree)

    if total_new > 0:
        copy_files = Confirm.ask("Copy files?")
    else:
        copy_files = False
        print("No new files to copy")

    if copy_files:
        for sub in dst_info.keys():
            # skip old
            if not dst_info[sub].new:
                continue

            # destination directory
            dst_sub = pathlib.Path(args.destination) / sub

            if not dst_sub.exists():
                dst_sub.mkdir()

            fdst = set(f.name for f in dst_sub.glob("*"))

            src_files = [f for f in src[sub] if f.name not in fdst]
            for sfile in track(src_files, description=f"Copying to {sub}"):
                sfile.copy_into(dst_sub, preserve_metadata=True)
    elif not copy_files and total_new > 0:
        print("No copying done")


if __name__ == "__main__":
    # argparse
    aparser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    aparser.add_argument(
        "-v",
        "--verbose",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
    )
    aparser.add_argument(
        "--dry-run",
        default=False,
        action="store_true",
        help="Show actions without executing",
    )
    aparser.add_argument("source", help="Location of the top directory with files")
    aparser.add_argument(
        "destination", help="Location of the top destination directory"
    )
    args = aparser.parse_args()

    # setup logging
    log_fmt = "%(message)s"
    logging.basicConfig(
        level=args.verbose, format=log_fmt, force=True, handlers=[RichHandler()]
    )

    # run main and return exit code
    try:
        main(args)
        LOG.info("DONE")
        sys.exit(0)
    except Exception as err:
        LOG.exception(err)
        sys.exit(1)
