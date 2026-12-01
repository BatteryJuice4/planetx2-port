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

# ---- optional recompiled code (personal builds only) --------------------------
# A disk game has no ROM to analyse: the code comes from a coverage map of your copy
# (which opcodes ran where), made by the launcher. See README.md.
option(PLANETX2_RECOMP "Build in recompiled code generated from a coverage map of your Planet X2 disk (personal builds only)" OFF)
set(PLANETX2_COVERAGE "" CACHE FILEPATH "Coverage map of your disk (<sha1>.bbcov); default: the one \"Record code\" keeps in your config folder")
if(PLANETX2_RECOMP)
    set(PLANETX2_RECOMP_DIR ${CMAKE_CURRENT_SOURCE_DIR}/external/breadbin-recomp)
    if(NOT EXISTS ${PLANETX2_RECOMP_DIR}/CMakeLists.txt)
        message(FATAL_ERROR "The breadbin-recomp submodule is missing. Run:\n  git submodule update --init --recursive")
    endif()
    set(_cov "${PLANETX2_COVERAGE}")
    if(NOT _cov)
        # Where the launcher's "Record code" setting keeps it (platform_coverage_dir()),
        # for the known disk.
        file(READ ${PLANETX2_GAMEPACK_DIR}/game.toml _toml)
        string(REGEX MATCH "known_sha1[ \t]*=[ \t]*\\[[^\"]*\"([0-9a-f]+)\"" _ "${_toml}")
        set(_sha1 "${CMAKE_MATCH_1}")
        if(WIN32)
            set(_cfg "$ENV{APPDATA}/breadbin-6502")
        elseif(APPLE)
            set(_cfg "$ENV{HOME}/Library/Application Support/breadbin-6502")
        elseif(NOT "$ENV{XDG_CONFIG_HOME}" STREQUAL "")
            set(_cfg "$ENV{XDG_CONFIG_HOME}/breadbin-6502")
        else()
            set(_cfg "$ENV{HOME}/.config/breadbin-6502")
        endif()
        set(_cov "${_cfg}/coverage/${_sha1}.bbcov")
    endif()
    if(NOT EXISTS "${_cov}")
        message(FATAL_ERROR "PLANETX2_RECOMP needs a coverage map of your disk, and there's none at\n"
                            "  ${_cov}\n"
                            "Play a while with \"Record code\" on (ROM tab), or pass -DPLANETX2_COVERAGE=/path/to/<sha1>.bbcov")
    endif()
    # The map names the disk it was recorded from: warn if it isn't a known copy.
    file(STRINGS "${_cov}" _cov_lines LIMIT_COUNT 2 LIMIT_INPUT 64)
    list(LENGTH _cov_lines _n)
    if(_n LESS 2)
        message(FATAL_ERROR "${_cov} isn't a coverage map (.bbcov)")
    endif()
    list(GET _cov_lines 1 _cov_sha1)
    file(READ ${PLANETX2_GAMEPACK_DIR}/game.toml _toml)
    string(FIND "${_toml}" "\"${_cov_sha1}\"" _known)
    if(_known EQUAL -1)
        message(WARNING "The coverage map is for disk ${_cov_sha1}, which isn't a known copy of Planet X2. "
                        "The recompiled code will only run with that disk.")
    endif()
    # The generator is a host tool: build it on its own (no clash with the launcher's targets).
    if(POLICY CMP0225)
        cmake_policy(SET CMP0225 NEW)   # install prefix of the tool build (it installs nothing)
    endif()
    include(ExternalProject)
    set(_tool_dir ${CMAKE_CURRENT_BINARY_DIR}/breadbin-recomp-tool)
    set(_tool ${_tool_dir}/bin/breadbin-recomp${CMAKE_EXECUTABLE_SUFFIX})
    ExternalProject_Add(planetx2_recomp_tool
        SOURCE_DIR ${PLANETX2_RECOMP_DIR}
        BINARY_DIR ${_tool_dir}
        CMAKE_ARGS -DCMAKE_BUILD_TYPE=Release -DRECOMP_BUILD_TESTS=OFF
                   -DCMAKE_RUNTIME_OUTPUT_DIRECTORY=${_tool_dir}/bin
                   -DCMAKE_RUNTIME_OUTPUT_DIRECTORY_RELEASE=${_tool_dir}/bin
        BUILD_COMMAND ${CMAKE_COMMAND} --build ${_tool_dir} --config Release --target breadbin-recomp
        INSTALL_COMMAND ""
        BUILD_BYPRODUCTS ${_tool}
        BUILD_ALWAYS ON)
    # Fixed shard count, so the file list is known when configuring. The launcher runs
    # the code only while the disk the map was recorded from is inserted.
    set(_gen ${CMAKE_CURRENT_BINARY_DIR}/generated)
    set(_shards 8)
    set(_outputs ${_gen}/program.c)
    math(EXPR _last "${_shards} - 1")
    foreach(i RANGE ${_last})
        list(APPEND _outputs ${_gen}/shard_00${i}.c)
    endforeach()
    add_custom_command(OUTPUT ${_outputs}
        COMMAND ${_tool} gen --coverage "${_cov}" --shards ${_shards} -o ${_gen}
        DEPENDS planetx2_recomp_tool ${_tool} "${_cov}"
        COMMENT "Recompiling the code in your Planet X2 coverage map to C (breadbin-recomp)"
        VERBATIM)
    add_custom_target(planetx2_recomp_generate DEPENDS ${_outputs})
    set(BB_RECOMP_SOURCES "${_outputs}" CACHE STRING "" FORCE)
    set(BB_RECOMP_INCLUDE ${PLANETX2_RECOMP_DIR}/runtime CACHE PATH "" FORCE)
    set(BB_RECOMP_DEPENDS planetx2_recomp_generate CACHE STRING "" FORCE)
    message(STATUS "Planet X2: recompiled code from ${_cov} (personal build: don't distribute it)")
else()
    set(BB_RECOMP_SOURCES "" CACHE STRING "" FORCE)
    set(BB_RECOMP_DEPENDS "" CACHE STRING "" FORCE)
endif()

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
