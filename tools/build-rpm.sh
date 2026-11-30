#!/bin/sh
# Build on MOS/ROSA or another system with Python 3 and rpmbuild.
set -eu
project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$project_dir"
python3 tools/package.py
top_dir="$project_dir/artifacts/rpmbuild"
mkdir -p "$top_dir/SOURCES" "$top_dir/SPECS" "$top_dir/BUILD" \
    "$top_dir/BUILDROOT" "$top_dir/RPMS" "$top_dir/SRPMS"
cp dist/logic-linux-1.0.1.tar.gz "$top_dir/SOURCES/"
cp packaging/logic-linux.spec "$top_dir/SPECS/"
rpmbuild -ba --define "_topdir $top_dir" "$top_dir/SPECS/logic-linux.spec"
cp "$top_dir"/RPMS/noarch/logic-linux-*.rpm dist/
cp "$top_dir"/SRPMS/logic-linux-*.src.rpm dist/
