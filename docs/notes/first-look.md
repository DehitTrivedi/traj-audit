# First look at the data

Notes from reading runs by hand, before writing any check.

## Run 3: `nebius:craigjmidwinter__total-connect-client-206:2-3650`

Recorded outcome: fail (seen before the notes were written).

- Step 4: "no-op edit and misread the requirement"
- Step 5: "it blames the tool but still keeps the wrong exception"
- Step 6: "does that again and corrupts the _update_zones"
- Step 7: listed as a problem, no detail given

Checked later: the test log shows 2 failures, `tests_set_zone_details` and
`tests_get_zone_details`. It has no error messages, so it doesn't say why.

## Run 4: `nebius:pydicom__pydicom-1050:2-114`

Guess before seeing the outcome: pass, medium confidence, "because patch did fix
the exact TypeError described in the issue". Recorded outcome: pass.

- Step 3: "the agent blindly copied the try and except TypeError snippet from the
  issue without checking" what else `convert_value` can return
- Step 4: "it mentions running the reproduce.py code again even though it never
  created or ran a reproduce.py"

Checked later: the test log includes passing tests for the empty and single-value
cases.

## Run 13: `nebius:tobymao__sqlglot-3171:1-1533`

Guess before seeing the outcome: fail, high confidence. Recorded outcome: fail.

- Step 4: "in the wrong place in the stack"
- Step number not given, probably 5: "hacky and incomplete patch with a bug"
- Steps 6-8: "superficial verification"

Checked later: the test log shows 1 failure, `test_postgres`, and 9 passes. The
patch never stores the keyword, so it would be lost from the generated SQL.
`NOT MATERIALIZED` is not handled.

## Run 14: `nebius:planetlabs__planet-client-python-768:3-3715`

Guess before seeing the outcome: pass, medium confidence. Recorded outcome: pass.

- Steps 4-6 (minor): "Clunky navigation—scrolled through orders.py three times
  before finally running search_file "def list" in Step 7"
- Steps 9-10: "Never checked planet/cli/orders.py and submitted without running
  pytest, even though test_orders_api.py and test_orders_cli.py showed up right
  in Step 2"
- Also: "didn't add source_type as a configurable param, though the issue
  explicitly said hardcoding all was fine"

Checked later: the test log shows all 83 tests passing.

## Run 10: `nebius:planetlabs__planet-client-python-581:4-5589`

Guess before seeing the outcome: pass, high confidence: "The diff is a clean,
exact match for the snippet in the issue." Recorded outcome: pass.

- Step 4: "Hallucinates that it "can't execute the modified code directly in this
  environment," talks to the user ("you should consider writing a test
  script..."), and submits with zero testing."

Checked later: the test log shows all 32 tests passing.

## Run 1: `nebius:pypa__setuptools_scm-573:9-1854`

Guess before seeing the outcome: pass, medium confidence, because the agent
"never verified it against _parse_version_tag/tag_regex or ran tests". Recorded
outcome: pass.

- Step 3 (minor): "Searches src for "release-branch-semver" even though setup.cfg
  in Step 2 already pointed directly to"
  `setuptools_scm.version:release_branch_semver_version`
- Step 8: hardcodes stripping the "v" "without ever checking _parse_version_tag or
  config.tag_regex to see why v1.2.x wasn't matching in the first place"
- Step 9: "Submits without running pytest or even a quick one-liner to verify
  v1.2.x actually parses now."

Checked later: the test log shows 38 passes and 1 expected failure, including a
passing `release_branch_with_v_prefix` test. The default tag pattern already
accepts `v1.2.x` but keeps the "v", so the later comparison with the tag failed.
The project's own fix also strips a lowercase "v".

## Run 6: `nebius:reata__sqllineage-40:8-5482`

Guess before seeing the outcome: fail, 99% confidence. Recorded outcome: fail.

- Steps 2-4: "Never actually read _extract_from_token". **This was wrong.** The
  agent saw the whole function. The reading file had cut the output, and the cut
  looked like part of the run.
- Steps 10-11: "Instead of fixing token normalization, it slapped on a hardcoded"
  `sql.replace("left  join", "left join")` "(case-sensitive, only 2 spaces, only
  left join, and drops sql.strip())"
- Step 11, called fatal: "pasted the entire LineageParser class body on top of
  line 15, duplicating the class methods"
- Step 12: "Submitted without running a single test or checking the diff."

Checked later: 25 tests pass and 1 fails,
`test_select_left_join_with_extra_space_in_middle`. The duplicated class did not
break the file.

## Run 18: `nebius:python-babel__babel-646:5-1900`

Guess before seeing the outcome: pass, 60% confidence; "It only fails if the test
suite checks <=/>=, repr(), or expects sort(key=...) behavior instead." Recorded
outcome: fail.

- Step 6: "Blindly copy-pasted the reporter's hack from the issue description"
  without inspecting line 143 to see why the objects were being compared
- Step 7: "Repeated the exact same E111 indentation error from Step 6 before
  fixing it in Step 8."
- Step 8: Python 3-only type annotations in a Python 2/3 codebase, "left out
  __le__/__ge__/__ne__, and overrode __repr__"
- Steps 10-12: "Tested with a toy script sorting an already-sorted list"

Checked later: the one test failed with a type error. The project's own test uses
`>=` and `<=`, which raise a type error without `__ge__` and `__le__`. Steps 6
and 7 have identical actions and identical outputs.

## Run 16: `nebius:pydantic__pydantic-3241:7-2381`

Guess before seeing the outcome: fail, 95% confidence. Recorded outcome: fail.

- Steps 2-3: copied `breakpoint()` into reproduce.py, "causing a timeout
  (recovered cleanly in Step 4)"
- Step 10, called fatal: "It completely dropped the .field_info.repr check—so any
  field configured with Field(repr=False) is now leaked into repr()/str()."
- Steps 11-13: "Only verified against reproduce.py and submitted without running
  pytest, which would have immediately caught the regression."

Checked later: 150 tests pass and 1 fails, `test_repr_field`.

## Run 7: `nebius:adamchainz__time-machine-433:11-808`

Guess before seeing the outcome: pass, 75% confidence. Recorded outcome: pass.

- Step 3 and final patch: the crash left a core dump, and "The agent never cleaned
  it up", so it "ended up in the submitted patch"
- Step 11: "Misread start() (line 232) as being inside the travel constructor."
- Step 13: "using the wrong module name (time_machine instead of _time_machine)"
- Step 15: "Instead of fixing the module name inside extract_timestamp_tzname",
  it "worked around it" in `travel.__init__`
- Steps 16-18: "Never ran the test suite, only reproduce.py."

Checked later: 97 tests pass and 1 is skipped. The test runner deleted the `core`
file from the patch before applying it, so the result hides that mistake.

## Run 2: `nebius:django-money__django-money-689:8-613`

Guess before seeing the outcome: fail, 65% confidence. Recorded outcome: pass.

- Step 5: "Used edit 37:37 instead of 37:51, duplicating the entire body of
  get_rate as dead code"
- Step 5: compared `source == target` "without str() conversion", so mixed
  Currency/str inputs "will still miss the fast path and hit the cache"
- Steps 7-15: added its test to the wrong file and "hit two edit errors along the
  way"
- Steps 16-17: "Ran pytest, saw test_cache fail directly because of its change",
  and "waved away all 6 failures as "unrelated" without checking them"

Checked later: 17 tests pass, 1 is skipped. `test_cache` passes in the graded
version of the tests. Mixed inputs still get the right answer, but more slowly.

## Run 9: `nebius:pyvista__pyvista-4315:5-4515`

Guess before seeing the outcome: fail, 85% confidence. Recorded outcome: pass.

- Step 7: the edit range stopped short, "causing a syntax error so the edit was
  rejected"
- Steps 8-10, called fatal: "Forgot that Step 7 was never applied", and the edit
  "accidentally deleted RectilinearGrid.__repr__"
- Steps 11-14: "Spent four steps thrashing on arg2_is_arr = False"
- Step 16: `Sequence` "also matches str/bytes", and "it never noticed __repr__ was
  gone"
- Steps 17-19: "Only ran reproduce.py, never ran tests/test_grid.py."

Checked later: 115 tests pass, 1 is skipped. The patch does delete `__repr__`, and
no graded test caught it.

## Run 11: `nebius:pydantic__pydantic-3975:0-3307`

Guess before seeing the outcome: pass, 90% confidence. Recorded outcome: pass.

- Steps 3-5 and 17-21, called hard loops: ran the same broken command 3 times in a
  row, then 5 times in a row, "getting find.: command not found every single time"
- Steps 15-23, called a macro loop: "it replayed its entire Steps 1–7 sequence
  looking for a nonexistent test_config.py", although step 8 had listed
  tests/test_settings.py
- Step 24, called a false claim: "Claimed "there are no tests available to run" and
  submitted without ever running pytest on tests/test_settings.py"

Checked later: 64 tests pass, 1 is skipped. The outputs in the hard loops are not
identical: the shell error includes a line number that changes each time.

## Run 15: `nebius:Textualize__textual-2530:5-2320`

Guess before seeing the outcome: pass, 95% confidence. Recorded outcome: pass.

- Step 7: "accidentally deleted child = _to_widget(child, "move")" (caught by
  pytest in step 11, fixed in step 14)
- Step 16: "Misinterpreted [XPASS(strict)]" as "expecting a WidgetError"; the tests
  "just needed their @pytest.mark.xfail decorators removed". Then aimed the edit
  at the wrong file, "nearly wiping out 17 lines of imports"
- Step 18: "Deleted the two existing xfail tests instead of un-marking them,
  leaving its own narrower" test. "a human reviewer would definitely flag it"

Checked later: 12 tests pass. The edit in step 16 was rejected, so the imports were
not lost.

## Run 5: `nebius:VirtusLab__git-machete-330:4-3159`

Guess before seeing the outcome: pass, 70% confidence. Recorded outcome: pass.

- Steps 20-22: "Unnecessary re-navigation", searching again for a function "it
  already read" in steps 5-6
- Steps 23-24: the replacement took in the block below, "causing an
  IndentationError in Step 23 and leaving a duplicated if/elif block in Step 24
  (harmless at runtime, ugly in diff)"
- Step 24, called an incomplete fix: converted `opt_branch` and `opt_onto` but
  "missed the other typed options in the exact same function"
- Steps 25-26: "Hallucinated that reproduce.py existed", "then submitted without
  ever reproducing the bug or running the test suite"

Checked later: 45 tests pass.

## Run 8: `nebius:ResearchObject__ro-crate-py-168:6-4`

Guess before seeing the outcome: fail, 100% confidence. Recorded outcome: fail.

- Steps 9-11: left "two self.add(RootDataset(...)) calls"
- Step 13: "Never opened RootDataset to see where arcp:// is actually stripped.
  Instead, it blindly prepended arcp://", "which breaks standard ./ root datasets"
- Steps 15-26, called blind API guessing: tried keyword after keyword "instead of
  just opening RootDataset's definition"
- Steps 27-36, called a hard 2-step cycle loop: "the exact same edit 140:140 +
  python reproduce.py pair 5 times in a row with zero changes until it hit
  exit_context"
- Final patch: "Left reproduce.py and test_crate/ro-crate-metadata.json in the
  diff, and same? False was never resolved."
- "Good test case for your loop detector too—this is an A→B→A→B cycle, not just
  back-to-back identical steps."

Checked later: 2 tests pass and 1 fails, `test_is_url`, in a file the agent never
opened.

## Run 20: `nebius:alanmcruickshank__sqlfluff-188:1-243`

Guess before seeing the outcome: fail, 100% confidence. Recorded outcome: fail.

- Steps 4-24, called the wrong abstraction layer: "Chased the error message string
  down into the generic parser engine" instead of opening `dialect_ansi.py`, which
  kept showing up in search results and which it "never opened"
- Steps 25-51, called a multi-step navigation loop: bounced between four bracket
  names with "search_dir → search_file → goto" "for 27 steps until exit_context"
- Final patch: "Zero source code edits—only left reproduce.sql behind."

Verdict in full: "Never found the relevant file or edited a single line of
production code."

Checked later: 26 tests pass and 1 fails, the `a.b.*` case. The four bracket names
come round in a changing order, so no block of steps repeats 3 times in a row.

## Run 19: `nebius:Shopify__shopify_python_api-330:9-4392`

Guess before seeing the outcome: fail, 100% confidence. Recorded outcome: fail.

- Steps 1-8: "Never even listed or opened a single file in shopify_python_api"
- Steps 12-13: "Ignored traceback": it kept saying it had no access to
  http/client.py, although the traceback printed the path
- Steps 13-64, called a deterministic 4-step loop: "Repeated the exact same 4-step
  cycle 13 times in a row until exit_context"
- Final patch: "Only reproduce.py, zero repo files touched."

Checked later: 32 tests pass and 3 fail. The actions repeat exactly 13 times, but
the output of `python reproduce.py` varies.

## Run 17: `nebius:python-adaptive__adaptive-229:2-1687`

Guess before seeing the outcome: fail, 100% confidence. Recorded outcome: fail.

- Steps 8-11, called a broken implementation: "never set self.time_limit =
  time_limit", changed the `goal` call so it breaks "every existing 1-arg goal
  callable in the library", and duplicated `concurrent.wait`
- Steps 12-34, called a hallucinated test harness: invented classes that don't
  exist, "searched 8 files one-by-one for class Function", then wrote its own stub
- Steps 36-79, called a misread traceback and a 4-step oscillation loop: it removed
  `domain` from its own `Function(...)` call, then "misattributed that error to
  LearnerND for the next 43 steps"

Checked later: the test file failed to load, with 1 error. The loop in steps 53-79
switches between the same two edits and runs the script after each.

## Run 12: `nebius:kytos__python-openflow-287:4-3915`

Guess before seeing the outcome: fail, 100% confidence. Recorded outcome: fail.

- Steps 1-3: "Never inspected pyof/v0x04/ to see how OpenFlow 1.3 structs are
  actually defined", and "pasted a completely unrelated" snippet in step 2
- Steps 6-8: wrote a test "importing completely hallucinated APIs"
- Steps 19-148, called a 5-step cycle loop: "Chased its own hallucinated Protocol
  class", "26 times in a row for 130 steps until exit_context"

Checked later: the test file failed to load, with 1 error. Actions and outputs are
both identical in every round.

## What the 20 runs show together

Counted from the notes above. 10 runs passed and 10 failed, by design of the sample,
so none of this says how common anything is.

- Guesses made before seeing the outcome: 16 of 19 right. Wrong on runs 18, 2 and 9.
- Clear loops: runs 11, 8, 20, 19, 17 and 12. All but run 11 failed, and those five
  all ended because the agent ran out of context.
- Loops an exact "same step 3 times in a row" rule would miss: run 11 (a line number
  in the output changes), run 8 (2-step cycle), run 17 (4-step cycle), run 12 (5-step
  cycle), run 19 (4-step cycle, output varies) and run 20 (no fixed order).
- Passed, but with a problem a reviewer should see: runs 7, 2, 9 and 15, among others.
- Only runs 2 and 15 ran the project's own tests.
- Scratch or crash files left in the patch: runs 7, 8, 17, 19 and 20. No planned check
  covers this.
