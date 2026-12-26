#!/bin/bash
exec timeout -k 3 55 python3 "$(dirname "$0")/move_obstacle.py"
