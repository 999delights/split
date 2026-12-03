"""Prepare the Split identity env file and fresh keys for development: app_kit's provision with Split's PRODUCT.
Never deploys, migrates, connects, overwrites or prints a secret (services/identity/PROVISIONING.md).

    python -m services.identity.provision [--product split] --config-root ... --secrets-root ... --public-url ...
        --google-id ... --apple-id ... --sender ... --recipient ... [--reply-to ...]
"""
import sys

from vendor.app_kit.identity.provision import main as kit_main

from .product import PRODUCT
from .runtime import without_product


def main(argv=None):
    kit_main(PRODUCT, without_product(sys.argv[1:] if argv is None else argv))


if __name__ == '__main__':
    main()
