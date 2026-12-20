CORE := ../../lib/achilles_core
CXXFLAGS := -std=c++17 -O1 -Wall -Wextra -Werror -I$(CORE) -fsanitize=address,undefined

test: test_core
	./test_core

test_core: test_core.cpp $(CORE)/crsf.cpp $(CORE)/control.cpp $(CORE)/crsf.h $(CORE)/control.h
	$(CXX) $(CXXFLAGS) -o $@ test_core.cpp $(CORE)/crsf.cpp $(CORE)/control.cpp

clean:
	rm -f test_core
.PHONY: test clean

# type-check the ESP32 glue against a stub Arduino surface
syntax:
	$(CXX) -std=c++17 -Wall -Wextra -Werror -fsyntax-only -Istub -I$(CORE) ../../src/main.cpp
.PHONY: syntax
