cmake_minimum_required(VERSION 3.20)
project(planetx2-port VERSION 0.1.0 LANGUAGES C CXX)   # version of the Planet X2 release packages

# Planet X2, built as a branded Breadbin-6502 executable with the game pack embedded.
# The launcher is a git submodule pinned to a tagged release.

set(PLANETX2_GAMEPACK_DIR ${CMAKE_CURRENT_SOURCE_DIR}/gamepacks/planet-x2)
set(PLANETX2_LAUNCHER_DIR ${CMAKE_CURRENT_SOURCE_DIR}/external/breadbin-6502)

if(NOT EXISTS ${PLANETX2_LAUNCHER_DIR}/CMakeLists.txt)
    message(FATAL_ERROR "The launcher submodule is missing. Run:\n  git submodule update --init --recursive")
endif()

# Launcher options for a branded build.
set(BB_GAMEPACK_DIR ${PLANETX2_GAMEPACK_DIR} CACHE PATH "" FORCE)
set(BB_OUTPUT_NAME "planet-x2" CACHE STRING "" FORCE)
set(BB_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(BB_PACKAGE_VERSION ${PROJECT_VERSION} CACHE STRING "" FORCE)
set(BB_PACKAGE_README ${CMAKE_CURRENT_SOURCE_DIR}/README.md CACHE FILEPATH "" FORCE)

# Put the executable at the top of the build folder.
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR})

add_subdirectory(${PLANETX2_LAUNCHER_DIR} breadbin-6502)

# Refuse to build against a launcher older than the game pack requires.
get_directory_property(PLANETX2_LAUNCHER_VERSION DIRECTORY ${PLANETX2_LAUNCHER_DIR} DEFINITION breadbin-6502_VERSION)
file(READ ${PLANETX2_GAMEPACK_DIR}/game.toml PLANETX2_TOML)
string(REGEX MATCH "min_launcher_version[ \t]*=[ \t]*\"([0-9.]+)\"" _ "${PLANETX2_TOML}")
set(PLANETX2_MIN_LAUNCHER "${CMAKE_MATCH_1}")
if(NOT PLANETX2_LAUNCHER_VERSION)
    message(FATAL_ERROR "Can't read the launcher version from the submodule")
endif()
if(PLANETX2_MIN_LAUNCHER AND PLANETX2_LAUNCHER_VERSION VERSION_LESS PLANETX2_MIN_LAUNCHER)
    message(FATAL_ERROR "game.toml needs Breadbin-6502 ${PLANETX2_MIN_LAUNCHER} or newer, "
                        "but the submodule is ${PLANETX2_LAUNCHER_VERSION}.")
endif()
message(STATUS "Planet X2: Breadbin-6502 ${PLANETX2_LAUNCHER_VERSION} (game pack needs >= ${PLANETX2_MIN_LAUNCHER})")

# ---- tests (pack validation; no ROMs needed) ---------------------------------
option(PLANETX2_BUILD_TESTS "Build the game pack tests" ON)
if(PLANETX2_BUILD_TESTS)
    enable_testing()
    add_executable(test_planetx2_pack tests/test_planetx2_pack.c)
    target_link_libraries(test_planetx2_pack PRIVATE bb_core)
    target_compile_definitions(test_planetx2_pack PRIVATE PLANETX2_PINNED_LAUNCHER="${PLANETX2_LAUNCHER_VERSION}")
    set_target_properties(test_planetx2_pack PROPERTIES C_STANDARD 11 C_STANDARD_REQUIRED ON)
    if(NOT MSVC)
        target_compile_options(test_planetx2_pack PRIVATE -Wall -Wextra)
    endif()
    add_test(NAME planetx2_pack COMMAND test_planetx2_pack ${PLANETX2_GAMEPACK_DIR}/game.toml)
endif()
