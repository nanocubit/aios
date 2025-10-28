# AIOS Source CMakeLists.txt

# Collect source files
file(GLOB_RECURSE CORE_SOURCES
    "*.cpp"
    "*.hpp"
)

# Create core library
add_library(aios_core STATIC)

target_sources(aios_core
    PRIVATE
        core.cpp
        execution.cpp
        resilience.cpp
        telemetry.cpp
)

target_include_directories(aios_core
    PUBLIC
        $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/../include>
        $<INSTALL_INTERFACE:include>
)

# Link required libraries
target_link_libraries(aios_core
    PUBLIC
        Threads::Threads
)

# Add compiler-specific options
target_compile_features(aios_core PUBLIC cxx_std_23)

# Set properties
set_target_properties(aios_core PROPERTIES
    VERSION ${PROJECT_VERSION}
    SOVERSION ${PROJECT_VERSION_MAJOR}
    PUBLIC_HEADER "${CMAKE_CURRENT_SOURCE_DIR}/../include/aios/core.hpp"
    POSITION_INDEPENDENT_CODE ON
)

# Precompiled headers
if(CMAKE_VERSION VERSION_GREATER_EQUAL "3.16")
    target_precompile_headers(aios_core PRIVATE
        <memory>
        <string>
        <vector>
        <unordered_map>
        <chrono>
        <atomic>
        <mutex>
        <future>
        <thread>
    )
endif()

# Debug information
if(CMAKE_BUILD_TYPE STREQUAL "Debug")
    target_compile_options(aios_core PRIVATE
        -g
        -O0
        -DDEBUG
        -Wall
        -Wextra
        -Wpedantic
    )
    
    # Add debug definitions
    target_compile_definitions(aios_core PRIVATE
        AIOS_DEBUG=1
        AIOS_ENABLE_ASSERTIONS=1
        AIOS_ENABLE_LOGGING=1
    )
else()
    target_compile_options(aios_core PRIVATE
        -O3
        -DNDEBUG
        -march=native
    )
    
    # Release definitions
    target_compile_definitions(aios_core PRIVATE
        AIOS_DEBUG=0
        AIOS_ENABLE_ASSERTIONS=0
        AIOS_ENABLE_LOGGING=0
    )
endif()

# Platform-specific optimizations
if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
    target_compile_options(aios_core PRIVATE
        -pthread
        -ldl
    )
    
    # Linux-specific features
    target_compile_definitions(aios_core PRIVATE
        AIOS_PLATFORM_LINUX=1
        AIOS_HAS_EPOLL=1
    )
elseif(CMAKE_SYSTEM_NAME STREQUAL "Windows")
    target_compile_definitions(aios_core PRIVATE
        AIOS_PLATFORM_WINDOWS=1
        AIOS_HAS_IOCP=1
        _WIN32_WINNT=0x0601  # Windows 7+
    )
    
    # Windows-specific libraries
    target_link_libraries(aios_core PUBLIC
        ws2_32
        mswsock
    )
elseif(CMAKE_SYSTEM_NAME STREQUAL "Darwin")
    target_compile_definitions(aios_core PRIVATE
        AIOS_PLATFORM_MACOS=1
        AIOS_HAS_KQUEUE=1
    )
    
    # macOS-specific frameworks
    target_link_libraries(aios_core PUBLIC
        -framework CoreFoundation
        -framework SystemConfiguration
    )
endif()

# Architecture-specific optimizations
if(CMAKE_SYSTEM_PROCESSOR STREQUAL "x86_64" OR CMAKE_SYSTEM_PROCESSOR STREQUAL "AMD64")
    target_compile_options(aios_core PRIVATE
        -march=x86-64
        -mtune=generic
    )
    
    target_compile_definitions(aios_core PRIVATE
        AIOS_ARCH_X64=1
    )
elseif(CMAKE_SYSTEM_PROCESSOR STREQUAL "aarch64" OR CMAKE_SYSTEM_PROCESSOR STREQUAL "arm64")
    target_compile_options(aios_core PRIVATE
        -march=armv8-a
        -mtune=generic
    )
    
    target_compile_definitions(aios_core PRIVATE
        AIOS_ARCH_ARM64=1
    )
endif()

# Feature flags
option(AIOS_ENABLE_CUDA "Enable CUDA support" OFF)
option(AIOS_ENABLE_OPENCL "Enable OpenCL support" OFF)
option(AIOS_ENABLE_MPI "Enable MPI support" OFF)
option(AIOS_ENABLE_PROFILING "Enable profiling support" OFF)

# CUDA support
if(AIOS_ENABLE_CUDA AND CUDA_FOUND)
    target_sources(aios_core PRIVATE
        cuda/cuda_executor.cpp
        cuda/cuda_memory.cpp
        cuda/cuda_kernels.cu
    )
    
    target_include_directories(aios_core PRIVATE ${CUDA_INCLUDE_DIRS})
    target_link_libraries(aios_core PRIVATE ${CUDA_LIBRARIES})
    
    target_compile_definitions(aios_core PRIVATE AIOS_ENABLE_CUDA=1)
    
    # Set CUDA properties
    set_source_files_properties(cuda/cuda_kernels.cu PROPERTIES
        LANGUAGE CUDA
    )
endif()

# OpenCL support
if(AIOS_ENABLE_OPENCL AND OpenCL_FOUND)
    target_sources(aios_core PRIVATE
        opencl/opencl_executor.cpp
        opencl/opencl_memory.cpp
    )
    
    target_include_directories(aios_core PRIVATE ${OpenCL_INCLUDE_DIRS})
    target_link_libraries(aios_core PRIVATE ${OpenCL_LIBRARIES})
    
    target_compile_definitions(aios_core PRIVATE AIOS_ENABLE_OPENCL=1)
endif()

# MPI support
if(AIOS_ENABLE_MPI AND MPI_FOUND)
    target_sources(aios_core PRIVATE
        mpi/mpi_executor.cpp
        mpi/mpi_communicator.cpp
    )
    
    target_include_directories(aios_core PRIVATE ${MPI_INCLUDE_PATH})
    target_link_libraries(aios_core PRIVATE ${MPI_LIBRARIES})
    
    target_compile_definitions(aios_core PRIVATE AIOS_ENABLE_MPI=1)
endif()

# Profiling support
if(AIOS_ENABLE_PROFILING)
    target_sources(aios_core PRIVATE
        profiling/profiler.cpp
        profiling/performance_counters.cpp
    )
    
    target_compile_definitions(aios_core PRIVATE AIOS_ENABLE_PROFILING=1)
    
    # Link profiling libraries
    if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
        target_link_libraries(aios_core PRIVATE perf)
    endif()
endif()

# Sanitizer support
option(ENABLE_SANITIZER "Enable address sanitizer" OFF)
option(ENABLE_THREAD_SANITIZER "Enable thread sanitizer" OFF)
option(ENABLE_UB_SANITIZER "Enable undefined behavior sanitizer" OFF)

if(ENABLE_SANITIZER)
    target_compile_options(aios_core PRIVATE
        -fsanitize=address
        -g
        -fno-omit-frame-pointer
    )
    
    target_link_options(aios_core PRIVATE
        -fsanitize=address
    )
endif()

if(ENABLE_THREAD_SANITIZER)
    target_compile_options(aios_core PRIVATE
        -fsanitize=thread
        -g
    )
    
    target_link_options(aios_core PRIVATE
        -fsanitize=thread
    )
endif()

if(ENABLE_UB_SANITIZER)
    target_compile_options(aios_core PRIVATE
        -fsanitize=undefined
        -g
    )
    
    target_link_options(aios_core PRIVATE
        -fsanitize=undefined
    )
endif()

# Installation
install(TARGETS aios_core
    ARCHIVE DESTINATION ${CMAKE_INSTALL_LIBDIR}
    LIBRARY DESTINATION ${CMAKE_INSTALL_LIBDIR}
    RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR}
)

# Install headers
install(DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/../include/aios
    DESTINATION ${CMAKE_INSTALL_INCLUDEDIR}
    FILES_MATCHING PATTERN "*.hpp"
)

# Create pkg-config file
configure_file(
    ${CMAKE_CURRENT_SOURCE_DIR}/../cmake/aios.pc.in
    ${CMAKE_CURRENT_BINARY_DIR}/aios.pc
    @ONLY
)

install(FILES ${CMAKE_CURRENT_BINARY_DIR}/aios.pc
    DESTINATION ${CMAKE_INSTALL_LIBDIR}/pkgconfig
)

# Export targets
install(EXPORT aios_targets
    FILE aios_targets.cmake
    NAMESPACE aios::
    DESTINATION ${CMAKE_INSTALL_LIBDIR}/cmake/aios
)

# Create alias for convenience
add_library(aios::core ALIAS aios_core)

# Documentation generation
option(BUILD_DOCS "Build documentation" OFF)

if(BUILD_DOCS)
    find_package(Doxygen)
    if(DOXYGEN_FOUND)
        set(DOXYGEN_INPUT_DIR ${CMAKE_CURRENT_SOURCE_DIR}/../include)
        set(DOXYGEN_OUTPUT_DIR ${CMAKE_CURRENT_BINARY_DIR}/docs)
        
        configure_file(
            ${CMAKE_CURRENT_SOURCE_DIR}/../cmake/Doxyfile.in
            ${CMAKE_CURRENT_BINARY_DIR}/Doxyfile
            @ONLY
        )
        
        add_custom_target(docs
            COMMAND ${DOXYGEN_EXECUTABLE} ${CMAKE_CURRENT_BINARY_DIR}/Doxyfile
            WORKING_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}
            COMMENT "Generating API documentation with Doxygen"
            VERBATIM
        )
    endif()
endif()