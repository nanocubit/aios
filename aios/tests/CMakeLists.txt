# AIOS Tests CMakeLists.txt

# Find required packages for testing
find_package(GTest REQUIRED)

# Create test library with common test utilities
add_library(test_common STATIC)
target_sources(test_common PRIVATE
    test_utils.cpp
    test_helpers.cpp
)
target_include_directories(test_common PRIVATE
    ${CMAKE_SOURCE_DIR}/include
)
target_link_libraries(test_common PRIVATE
    aios_core
    GTest::gtest
    GTest::gtest_main
    Threads::Threads
)

# Collect test sources
file(GLOB TEST_SOURCES "*.cpp")

# Create individual test executables
foreach(TEST_SOURCE ${TEST_SOURCES})
    get_filename_component(TEST_NAME ${TEST_SOURCE} NAME)
    get_filename_component(TEST_EXT ${TEST_SOURCE} EXT)
    
    if(TEST_EXT STREQUAL ".cpp")
        add_executable(${TEST_NAME} ${TEST_SOURCE})
        
        target_link_libraries(${TEST_NAME} 
            PRIVATE 
                aios_core
                test_common
                GTest::gtest
                GTest::gtest_main
                Threads::Threads
        )
        
        target_include_directories(${TEST_NAME} 
            PRIVATE 
                ${CMAKE_SOURCE_DIR}/include
        )
        
        # Set output directory
        set_target_properties(${TEST_NAME} PROPERTIES
            RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/tests
        )
        
        # Add to test group
        set_target_properties(${TEST_NAME} PROPERTIES FOLDER "Tests")
        
        # Register as test
        add_test(NAME ${TEST_NAME} COMMAND ${TEST_NAME})
        
        # Set test properties
        set_tests_properties(${TEST_NAME} PROPERTIES
            TIMEOUT 300
            WORKING_DIRECTORY ${CMAKE_SOURCE_DIR}
        )
    endif()
endforeach()

# Create test runner executable
add_executable(run_all_tests
    test_runner.cpp
)

target_link_libraries(run_all_tests 
    PRIVATE 
            aios_core
            test_common
            GTest::gtest
            GTest::gtest_main
            Threads::Threads
)

target_include_directories(run_all_tests 
    PRIVATE 
            ${CMAKE_SOURCE_DIR}/include
)

set_target_properties(run_all_tests PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/tests
    FOLDER "Tests"
)

# Install test executables (optional)
install(TARGETS test_core run_all_tests
    RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR}/tests
    OPTIONAL
)

# Custom targets
add_custom_target(check
    COMMAND ${CMAKE_CTEST_COMMAND} --output-on-failure
    DEPENDS test_core
    COMMENT "Running all tests"
)

add_custom_target(test_verbose
    COMMAND ${CMAKE_CTEST_COMMAND} --verbose --output-on-failure
    DEPENDS test_core
    COMMENT "Running all tests with verbose output"
)

add_custom_target(test_parallel
    COMMAND ${CMAKE_CTEST_COMMAND} --parallel ${PROCESSOR_COUNT} --output-on-failure
    DEPENDS test_core
    COMMENT "Running all tests in parallel"
)

# Coverage support
if(CMAKE_BUILD_TYPE STREQUAL "Debug" AND CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
    find_program(GCOV_PATH gcov)
    find_program(LCOV_PATH lcov)
    
    if(GCOV_PATH AND LCOV_PATH)
        # Enable coverage flags
        target_compile_options(test_core PRIVATE --coverage)
        target_link_options(test_core PRIVATE --coverage)
        
        # Coverage targets
        add_custom_target(coverage
            COMMAND ${LCOV_PATH} --directory . --capture --output-file coverage.info
            COMMAND ${LCOV_PATH} --directory . --extract coverage.info
            COMMAND ${LCOV_PATH} --directory . --remove coverage.info '/usr/*' --output-file coverage.info
            COMMAND genhtml coverage.info --output-directory coverage_html
            DEPENDS test_core
            COMMENT "Generating code coverage report"
        )
        
        add_custom_target(coverage_clean
            COMMAND ${CMAKE_COMMAND} -E remove_directory coverage_html
            COMMAND ${CMAKE_COMMAND} -E remove coverage.info
            COMMENT "Cleaning coverage files"
        )
    endif()
endif()

# Benchmark support
option(BUILD_BENCHMARKS "Build benchmark tests" OFF)

if(BUILD_BENCHMARKS)
    find_package(benchmark REQUIRED)
    
    # Create benchmark executable
    add_executable(aios_benchmarks
        benchmark_core.cpp
        benchmark_execution.cpp
        benchmark_resilience.cpp
    )
    
    target_link_libraries(aios_benchmarks 
        PRIVATE 
                aios_core
                benchmark::benchmark
                benchmark::benchmark_main
                Threads::Threads
    )
    
    target_include_directories(aios_benchmarks 
        PRIVATE 
                ${CMAKE_SOURCE_DIR}/include
    )
    
    set_target_properties(aios_benchmarks PROPERTIES
        RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/benchmarks
        FOLDER "Benchmarks"
    )
    
    add_custom_target(run_benchmarks
        COMMAND aios_benchmarks --benchmark_format=console --benchmark_out=benchmark.json
        DEPENDS aios_benchmarks
        COMMENT "Running performance benchmarks"
    )
endif()

# Memory testing support
option(ENABLE_MEMORY_TESTING "Enable memory testing tools" OFF)

if(ENABLE_MEMORY_TESTING)
    find_package(Valgrind)
    
    if(VALGRIND_FOUND)
        add_custom_target(test_memory
            COMMAND valgrind --leak-check=full --show-leak-kinds=all ${CMAKE_BINARY_DIR}/tests/test_core
            DEPENDS test_core
            COMMENT "Running memory tests with Valgrind"
        )
    endif()
endif()

# Fuzzing support
option(ENABLE_FUZZING "Enable fuzz testing" OFF)

if(ENABLE_FUZZING)
    # Add fuzzing flags
    target_compile_options(test_core PRIVATE
        -fsanitize=fuzzer,address,undefined
        -g
    )
    
    target_link_options(test_core PRIVATE
        -fsanitize=fuzzer,address,undefined
    )
    
    # Create fuzz target
    add_custom_target(fuzz
        COMMAND ${CMAKE_BINARY_DIR}/tests/test_core -max_len=1000 -dict=fuzz_dict.txt
        DEPENDS test_core
        COMMENT "Running fuzz tests"
    )
endif()