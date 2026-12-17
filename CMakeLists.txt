cmake_minimum_required(VERSION 3.21)
project(Worms3DRecomp LANGUAGES C CXX)

set(PS2RECOMP_DIR "${CMAKE_CURRENT_SOURCE_DIR}/external/PS2Recomp")
if(NOT EXISTS "${PS2RECOMP_DIR}/CMakeLists.txt")
    message(FATAL_ERROR "Sous-module PS2Recomp absent : git submodule update --init --recursive")
endif()

# Les outils de PS2Recomp supposent être le projet CMake racine
# (CMAKE_SOURCE_DIR) : on les construit donc à part, en projet externe.
include(ExternalProject)
ExternalProject_Add(ps2recomp_tools
    SOURCE_DIR "${PS2RECOMP_DIR}"
    CMAKE_ARGS
        -DCMAKE_BUILD_TYPE=$<IF:$<CONFIG:>,Release,$<CONFIG>>
        -DPS2X_BUILD_RUNTIME=OFF
        -DPS2X_BUILD_TEST=OFF
        -DPS2X_BUILD_STUDIO=OFF
    BUILD_COMMAND "${CMAKE_COMMAND}" --build <BINARY_DIR> --config $<IF:$<CONFIG:>,Release,$<CONFIG>>
    INSTALL_COMMAND ""
)
ExternalProject_Get_Property(ps2recomp_tools BINARY_DIR)
set(PS2RECOMP_TOOLS_DIR "${BINARY_DIR}")

# Le runtime, lui, s'intègre directement : il ne dépend pas de CMAKE_SOURCE_DIR.
set(PS2X_BUILD_RECOMP OFF CACHE BOOL "" FORCE)
set(PS2X_BUILD_ANALYZER OFF CACHE BOOL "" FORCE)
set(PS2X_BUILD_TEST OFF CACHE BOOL "" FORCE)
set(PS2X_BUILD_STUDIO OFF CACHE BOOL "" FORCE)
add_subdirectory("${PS2RECOMP_DIR}" ps2recomp)

# Étape 1 : ELF -> C++ dans generated/ (cmake --build build --target recompile).
set(WORMS3D_GENERATED_DIR "${CMAKE_CURRENT_SOURCE_DIR}/generated")
add_custom_target(recompile
    COMMAND "${CMAKE_COMMAND}" -DTOOLS_DIR=${PS2RECOMP_TOOLS_DIR}
            -DCONFIG=${CMAKE_CURRENT_SOURCE_DIR}/config/worms3d.toml
            -P "${CMAKE_CURRENT_SOURCE_DIR}/cmake/RunRecomp.cmake"
    WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
    COMMENT "Recompilation de extracted/SLES_518.43 vers generated/"
    VERBATIM
)
add_dependencies(recompile ps2recomp_tools)

# Étape 2 : le jeu natif, construit une fois generated/ rempli puis CMake relancé.
if(EXISTS "${WORMS3D_GENERATED_DIR}/register_functions.cpp")
    file(GLOB WORMS3D_GENERATED_SOURCES CONFIGURE_DEPENDS "${WORMS3D_GENERATED_DIR}/*.cpp")
    add_executable(worms3d
        "${PS2RECOMP_DIR}/ps2xRuntime/src/main.cpp"
        ${WORMS3D_GENERATED_SOURCES}
    )
    target_include_directories(worms3d PRIVATE "${WORMS3D_GENERATED_DIR}")
    target_link_libraries(worms3d PRIVATE ps2_runtime)
    if(MSVC)
        # Conflit de symbole CloseWindow entre WinAPI et raylib, comme ps2EntryRunner.
        target_link_options(worms3d PRIVATE /FORCE:MULTIPLE)
        target_compile_options(worms3d PRIVATE /bigobj /FS)
    endif()
    ps2x_stage_ffmpeg_runtime_dlls(worms3d)
else()
    message(STATUS "generated/ est vide : lance la cible `recompile`, puis reconfigure CMake pour construire worms3d.")
endif()
