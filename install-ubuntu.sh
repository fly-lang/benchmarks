#!/usr/bin/env bash
# install-ubuntu.sh — what run.py needs on Ubuntu (24.04) besides Fly, from the packages of the
# system: the compilers of the other languages and the libraries of the Benchmarks Game programs.
#
#   sudo bash install-ubuntu.sh
#
# C and C++ (gcc, g++), Rust (rustc, cargo), Go, Java (JDK 21), Python 3, taskset, and for
# regex-redux PCRE2 (C) and Boost.Regex (C++); its Rust program takes the crate `regex` from
# crates.io when it is built. The versions are the ones of Ubuntu, older than the ones the
# workflow installs on GitHub: good for trying the programs, not for publishing figures.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
    echo "error: run it as root: sudo bash $0" >&2
    exit 1
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
    build-essential gcc g++ \
    rustc cargo \
    golang-go \
    openjdk-21-jdk-headless \
    python3 \
    util-linux \
    libpcre2-dev libboost-regex-dev \
    ca-certificates

echo
for tool in gcc g++ rustc cargo go javac java python3 taskset; do
    if command -v "$tool" > /dev/null; then
        echo "ok       $tool: $(command -v "$tool")"
    else
        echo "MISSING  $tool"
    fi
done
