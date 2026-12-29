"""A local S3 test server that checks signatures, on 127.0.0.1 only.

    uv run --no-project --with 'moto[server]==5.*' python checks/s3_server.py STATE_FOLDER

moto (Apache-2.0) recomputes each signature with botocore once its access checks
are on. The keys are made up here, by moto, and are worth nothing elsewhere. They
go to STATE_FOLDER/s3.json. The process ends when its standard input closes.
"""
import json
import os
import sys
from importlib.metadata import version

import boto3
from moto.core import enable_iam_authentication
from moto.server import ThreadedMotoServer

folder = sys.argv[1]
server = ThreadedMotoServer(ip_address="127.0.0.1", port=0, verbose=False)
server.start()
host, port = server.get_host_and_port()
endpoint = "http://%s:%d" % (host, port)
setup = dict(endpoint_url=endpoint, region_name="us-east-1", aws_access_key_id="dummy", aws_secret_access_key="dummy")
iam = boto3.client("iam", **setup)
iam.create_user(UserName="watcher")
iam.put_user_policy(UserName="watcher", PolicyName="s3", PolicyDocument=json.dumps({
    "Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": "s3:*", "Resource": "*"}]}))
key = iam.create_access_key(UserName="watcher")["AccessKey"]
boto3.client("s3", **setup).create_bucket(Bucket="page-watcher-test")
with enable_iam_authentication():
    with open(os.path.join(folder, "s3.tmp"), "w") as out:
        json.dump({"endpoint": endpoint, "id": key["AccessKeyId"], "secret": key["SecretAccessKey"],
                   "versions": "moto %s, botocore %s" % (version("moto"), version("botocore"))}, out)
    os.replace(os.path.join(folder, "s3.tmp"), os.path.join(folder, "s3.json"))
    sys.stdin.read()
server.stop()
