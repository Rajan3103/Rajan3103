$ mvn clean compile test --batch-mode

[INFO] Scanning for projects...
[INFO] -------------------< com.rajan:developer-profile >--------------------
[INFO] Building Karthig Rajan S Profile 2026.1.0
[INFO] --------------------------------[ jar ]---------------------------------
[INFO] --- maven-compiler-plugin:3.11.0:compile (default-compile) ---
[INFO] Compiling 7 source files with OpenJDK 21.0.4 to target/classes
[INFO]
[INFO] --- maven-surefire-plugin:3.0.0:test (default-test) ---
[INFO] Running com.rajan.tests.DocDriftBenchmarkTest
[INFO] Tests run: 8, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.412 s
[INFO] Running com.rajan.tests.ZilogicQueryOptimizationTest
[INFO] [BENCHMARK] Query Latency Reduction: 30.2% verified
[INFO] Tests run: 6, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.180 s
[INFO]
[INFO] ------------------------------------------------------------------------
[INFO] BUILD SUCCESS
[INFO] Total time:  1.428 s
[INFO] Finished at: 2026-10-13T18:50:00+05:30
[INFO] ------------------------------------------------------------------------
