INCLUDE(FindPkgConfig)
PKG_CHECK_MODULES(PC_BLUETOOTHLE bluetoothLE)

FIND_PATH(
    BLUETOOTHLE_INCLUDE_DIRS
    NAMES bluetoothLE/api.h
    HINTS $ENV{BLUETOOTHLE_DIR}/include
        ${PC_BLUETOOTHLE_INCLUDEDIR}
    PATHS ${CMAKE_INSTALL_PREFIX}/include
          /usr/local/include
          /usr/include
)

FIND_LIBRARY(
    BLUETOOTHLE_LIBRARIES
    NAMES gnuradio-bluetoothLE
    HINTS $ENV{BLUETOOTHLE_DIR}/lib
        ${PC_BLUETOOTHLE_LIBDIR}
    PATHS ${CMAKE_INSTALL_PREFIX}/lib
          ${CMAKE_INSTALL_PREFIX}/lib64
          /usr/local/lib
          /usr/local/lib64
          /usr/lib
          /usr/lib64
          )

include("${CMAKE_CURRENT_LIST_DIR}/bluetoothLETarget.cmake")

INCLUDE(FindPackageHandleStandardArgs)
FIND_PACKAGE_HANDLE_STANDARD_ARGS(BLUETOOTHLE DEFAULT_MSG BLUETOOTHLE_LIBRARIES BLUETOOTHLE_INCLUDE_DIRS)
MARK_AS_ADVANCED(BLUETOOTHLE_LIBRARIES BLUETOOTHLE_INCLUDE_DIRS)
