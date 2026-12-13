@echo off
cd C:\DJSCE\DJSCE
set FILTER_BRANCH_SQUELCH_WARNING=1
git filter-branch --force --tree-filter "rm -f Labs/agentic ai/.env" -- --all
echo Done. Please run: git push origin main --force