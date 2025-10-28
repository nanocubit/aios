# AIOS Examples CMakeLists.txt

# Create examples directory
file(GLOB EXAMPLE_SOURCES "*.cpp")

# Create individual example executables
foreach(EXAMPLE_SOURCE ${EXAMPLE_SOURCES})
    get_filename_component(EXAMPLE_NAME ${EXAMPLE_SOURCE} NAME)
    get_filename_component(EXAMPLE_EXT ${EXAMPLE_SOURCE} EXT)
    
    if(EXAMPLE_EXT STREQUAL ".cpp")
        add_executable(${EXAMPLE_NAME} ${EXAMPLE_SOURCE})
        
        target_link_libraries(${EXAMPLE_NAME} 
            PRIVATE 
                aios_core
                Threads::Threads
        )
        
        target_include_directories(${EXAMPLE_NAME} 
            PRIVATE 
                ${CMAKE_SOURCE_DIR}/include
        )
        
        # Set output directory
        set_target_properties(${EXAMPLE_NAME} PROPERTIES
            RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/examples
        )
        
        # Add to examples group
        set_target_properties(${EXAMPLE_NAME} PROPERTIES FOLDER "Examples")
    endif()
endforeach()

# Install examples
install(TARGETS core_demo python_demo
    RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR}/examples
)

# Copy Python examples
install(FILES python_demo.py
    DESTINATION ${CMAKE_INSTALL_BINDIR}/examples
    PERMISSIONS OWNER_READ OWNER_WRITE OWNER_EXECUTE 
                GROUP_READ GROUP_EXECUTE 
                WORLD_READ WORLD_EXECUTE
)

# Create examples target
add_custom_target(examples
    COMMAND ${CMAKE_COMMAND} --build ${CMAKE_BINARY_DIR} --target core_demo
    COMMAND ${CMAKE_COMMAND} --build ${CMAKE_BINARY_DIR} --target python_demo
    COMMENT "Building all examples"
)

# Add examples to 'all' target (optional)
# set_target_properties(examples PROPERTIES EXCLUDE_FROM_ALL TRUE)