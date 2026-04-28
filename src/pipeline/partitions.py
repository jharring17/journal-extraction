import dagster as dg

# One partition per physical file. The sensor in definitions.py adds new
# partition keys as files appear in the data directory.
file_partitions = dg.DynamicPartitionsDefinition(name="journal_files")
