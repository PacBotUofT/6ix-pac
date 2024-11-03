import pandas as pd

# Load the CSV file
df = pd.read_csv('path_comparison.csv')

# Analyze cases where path lengths are not the same
path_length_diff = df[df['Path_Lengths_Same'] == False]

# Count the number of times each algorithm "wins" in terms of shorter path length
astar_wins = path_length_diff[path_length_diff['A*_Path_Length'] < path_length_diff['Bidirectional_A*_Path_Length']].shape[0]
bidirectional_wins = path_length_diff[path_length_diff['A*_Path_Length'] > path_length_diff['Bidirectional_A*_Path_Length']].shape[0]

# Calculate the average time taken for both algorithms across all cases
average_time_astar = df['Time_A*_ns'].mean()
average_time_bidirectional = df['Time_Bidirectional_A*_ns'].mean()

# Determine which algorithm is faster on average
faster_algorithm = "A*" if average_time_astar < average_time_bidirectional else "Bidirectional A*"

# Write the analysis to a text file
with open('path_length_analysis.txt', 'w') as f:
    f.write("Path Length Comparison Analysis:\n")
    f.write(f"Number of cases where A* had a shorter path: {astar_wins}\n")
    f.write(f"Number of cases where Bidirectional A* had a shorter path: {bidirectional_wins}\n")
    f.write("\n")
    f.write("Average Time Analysis:\n")
    f.write(f"Average time taken by A*: {average_time_astar:.2f} ns\n")
    f.write(f"Average time taken by Bidirectional A*: {average_time_bidirectional:.2f} ns\n")
    f.write(f"The algorithm that is faster on average: {faster_algorithm}\n")

# Print completion message
print("Analysis complete. The results have been written to 'path_length_analysis.txt'.")
