all:
	clang -Wall -Wextra -O3 main.c -o simulator

clean:
	rm -f simulator