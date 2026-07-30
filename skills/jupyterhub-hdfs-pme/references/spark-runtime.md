# Spark, PME, and PDP runtime

## Startup sequence

1. Load the private cluster configuration without printing values.
2. Set remote `SPARK_HOME` and `HADOOP_CONF_DIR`.
3. Build Spark configuration for YARN.
4. Put approved proxy JVM options on both driver and executor.
5. Add the configured masking JARs.
6. Create or reuse the Spark session.
7. In a separate connector call, verify `applicationId` and master.
8. Obtain PME credentials from the configured remote secret source.
9. Set PME Parquet keys through Hadoop configuration.
10. Verify approved partitions through the JVM FileSystem API.

Spark/YARN startup may outlive the connector timeout. Inspect the existing kernel and
`applicationId` before retrying.

## PME configuration rule

Set Parquet encryption properties only after Spark exists:

```python
hc = spark.sparkContext._jsc.hadoopConfiguration()
hc.set("parquet.crypto.factory.class", configured_crypto_factory)
hc.set("parquet.encryption.key.access.token", remote_pme_token)
hc.set("parquet.encryption.kms.client.class", configured_kms_client)
hc.set("parquet.encryption.kms.instance.url", configured_kms_instance)
```

Do not place `parquet.*` values in `SparkConf`; Spark can silently ignore non-Spark properties.
Never print the Hadoop configuration.

## PME versus PDP

- Use direct PME Parquet reading when the approved source specifies PME and a direct HDFS path.
- The bundled renderer does not yet implement the PDP legacy wrapper. Return
  `BLOCKED_CAPABILITY` when the approved source requires it; do not substitute a direct PME read.
- Read plain Parquet directly when the source specifies `plain`; do not initialise decryption
  unnecessarily.

The adapter must follow the approved source metadata. It must not guess an encryption mode.

## Partition checks

Use the Hadoop JVM FileSystem API attached to the active Spark session. Do not depend on a shell
`hdfs` command whose DNS, classpath, or Hadoop configuration may differ from Spark.

Supported partition styles:

- `ym_ymd`: `ym=YYYYMM/ymd=YYYYMMDD`
- `bare_ym_ymd`: `YYYYMM/YYYYMMDD`
- `partition_date`: `partition_date=YYYY-MM-DD`

Read only explicit approved partitions.

## Collection rules

- Keep source matching, filters, joins, and aggregation on Spark.
- Never collect raw source rows for discovery.
- Count the complete aggregate result before delivery.
- Apply no implicit `limit`.
- Collect only a validated aggregate result within the execution-profile bounds.
- Drop unapproved and large source columns before any collection.
