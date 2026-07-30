# Private cluster configuration

Keep infrastructure configuration outside the skill at:

```text
~/.config/zalopay/cluster.json
```

Start from `assets/cluster-config.example.json`. Replace placeholders locally. Never commit the
filled file.

The configuration holds endpoints, logical cluster names, Spark paths, proxy settings, JAR
locations, queue selection, token-guide locations, and secret-injection mode. It must not hold
credential values.

Required fields:

| Field | Purpose |
| --- | --- |
| `jupyterhub_base_url` | Connector target |
| `jupyter_token_help_url` | Approved user-facing token acquisition guide |
| `pme_token_help_url` | Approved PME token acquisition guide |
| `spark_home` | Remote Spark installation |
| `hadoop_conf_dir` | Remote Hadoop configuration |
| `logical_hdfs_cluster` | Stable HDFS authority used by approved paths |
| `kms_instance_url` | PME service endpoint |
| `proxy_host`, `proxy_port` | Approved network proxy |
| `masking_jars` | PME/PDP runtime JARs |
| `yarn_queue` | Approved queue |
| `s3a_region` | KMS region |
| `pme_secret_mode` | `connector_env` or `remote_secret_file` |
| `remote_pme_secret_file` | Required only for `remote_secret_file` |

Run `scripts/check_readiness.py` after creating or changing the file. The check reports missing
field names but does not print configured values.

Policy profiles remain separate. Do not copy these infrastructure values into a portable Jupyter
execution profile, query preview, handoff, result summary, or delivery manifest.
