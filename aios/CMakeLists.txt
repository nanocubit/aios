cmake_minimum_required(VERSION 3.28)
project(aios VERSION 1.0.0 LANGUAGES CXX CUDA)

# Set C++ standard
set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# Set CUDA standard
set(CMAKE_CUDA_STANDARD 17)
set(CMAKE_CUDA_STANDARD_REQUIRED ON)

# Build type
if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release)
endif()

# Compiler flags
set(CMAKE_CXX_FLAGS_DEBUG "-g -O0 -Wall -Wextra -Wpedantic")
set(CMAKE_CXX_FLAGS_RELEASE "-O3 -DNDEBUG -march=native")

# CUDA flags
set(CMAKE_CUDA_FLAGS_DEBUG "-g -G -O0")
set(CMAKE_CUDA_FLAGS_RELEASE "-O3 -DNDEBUG")

# Find packages
find_package(PkgConfig REQUIRED)
find_package(Threads REQUIRED)

# Find CUDA
find_package(CUDA 12.3 REQUIRED)
enable_language(CUDA)

# Find Python
find_package(Python 3.14 REQUIRED COMPONENTS Interpreter Development)

# Find pybind11
find_package(pybind11 2.11 REQUIRED)

# Find required libraries
find_package(OpenSSL REQUIRED)
find_package(nlohmann_json 3.11 REQUIRED)
find_package(spdlog 1.12 REQUIRED)
find_package(fmt 10.1 REQUIRED)

# CUDA libraries
find_package(CUDAToolkit REQUIRED)
find_package(CUBLAS REQUIRED)
find_package(CURAND REQUIRED)
find_package(CUSOLVER REQUIRED)
find_package(CUSPARSE REQUIRED)

# Include directories
include_directories(
    ${CMAKE_CURRENT_SOURCE_DIR}/include
    ${CUDA_INCLUDE_DIRS}
    ${PYTHON_INCLUDE_DIRS}
)

# Add subdirectories
add_subdirectory(src)
add_subdirectory(python)
add_subdirectory(examples)
add_subdirectory(tests)

# Testing
enable_testing()

# Installation
include(GNUInstallDirs)

install(DIRECTORY include/ DESTINATION ${CMAKE_INSTALL_INCLUDEDIR})

# Package configuration
include(CMakePackageConfigHelpers)

configure_package_config_file(
    "${CMAKE_CURRENT_SOURCE_DIR}/cmake/aios-config.cmake.in"
    "${CMAKE_CURRENT_BINARY_DIR}/aios-config.cmake"
    INSTALL_DESTINATION ${CMAKE_INSTALL_LIBDIR}/cmake/aios
)

write_basic_package_version_file(
    "${CMAKE_CURRENT_BINARY_DIR}/aios-config-version.cmake"
    VERSION ${PROJECT_VERSION}
    COMPATIBILITY SameMajorVersion
)

install(FILES
    "${CMAKE_CURRENT_BINARY_DIR}/aios-config.cmake"
    "${CMAKE_CURRENT_BINARY_DIR}/aios-config-version.cmake"
    DESTINATION ${CMAKE_INSTALL_LIBDIR}/cmake/aios
)

# CPack configuration
include(CPack)
set(CPACK_PACKAGE_NAME "AIOS")
set(CPACK_PACKAGE_VERSION ${PROJECT_VERSION})
set(CPACK_PACKAGE_DESCRIPTION_SUMMARY "Artificial Intelligence Operating System")
set(CPACK_PACKAGE_VENDOR "AIOS Team")
set(CPACK_PACKAGE_CONTACT "team@aios.io")
set(CPACK_RESOURCE_FILE_LICENSE "${CMAKE_CURRENT_SOURCE_DIR}/LICENSE")
set(CPACK_RESOURCE_FILE_README "${CMAKE_CURRENT_SOURCE_DIR}/README.md")

if(WIN32)
    set(CPACK_GENERATOR "NSIS;ZIP")
else()
    set(CPACK_GENERATOR "TGZ;DEB;RPM")
endif()