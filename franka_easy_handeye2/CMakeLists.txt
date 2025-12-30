cmake_minimum_required(VERSION 3.8)
project(franka_easy_handeye2)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)

# Install launch files and config
install(DIRECTORY
  launch
  config
  DESTINATION share/${PROJECT_NAME}
)

# Install scripts
install(PROGRAMS
  scripts/aruco_to_tf.py
  scripts/aruco_visualizer.py
  DESTINATION lib/${PROJECT_NAME}
)

ament_package()

