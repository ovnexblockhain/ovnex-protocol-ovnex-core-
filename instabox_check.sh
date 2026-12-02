#!/bin/bash
chmod 600 /tmp/ovnex_key.pem
ssh -i /tmp/ovnex_key.pem -o StrictHostKeyChecking=no azureuser@172.174.131.15 << 'ENDSSH'
python3 /tmp/node_status.py
ENDSSH