cmake_minimum_required(VERSION 3.20)
project(routepick_benchmark LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(routepick_bench src/main.cpp)
target_include_directories(routepick_bench PRIVATE src)

if (MSVC)
  target_compile_options(routepick_bench PRIVATE /W4)
else()
  target_compile_options(routepick_bench PRIVATE -Wall -Wextra -O2)
endif()
