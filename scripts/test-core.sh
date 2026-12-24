#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${JAVA_HOME:?Set JAVA_HOME to JDK17+}"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
"$JAVA_HOME/bin/javac" --release 17 -d "$TMP" core/src/main/java/org/callconcierge/core/Session.java core/src/test/java/org/callconcierge/core/SessionTest.java
"$JAVA_HOME/bin/java" -cp "$TMP" org.callconcierge.core.SessionTest
