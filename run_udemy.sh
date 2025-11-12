#!/usr/bin/env zsh
# run_udemy.sh — open Brave and log in to Udemy using uv environment

cd "$(dirname "$0")"       # go to project directory
uv run udemy_login_brave
