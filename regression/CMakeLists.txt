file(STRINGS "cases.txt" TEST_CASES)

include(esma_regression_tests)
esma_add_regression_tests(
  NAME achem
  DATA_PATH GEOSagcm_GridComp/GEOSphysics_GridComp/GEOSchem_GridComp/ACHEM
  TEST_CASES ${TEST_CASES}
)
