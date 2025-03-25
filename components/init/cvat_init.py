import os, sys, json, time
from pathlib import Path
from cvat_sdk import make_client
from cvat_sdk.api_client.exceptions import NotFoundException
from cvat_sdk.api_client.models import OrganizationWriteRequest

def main():
    server_url = "http://cvat-server:8080"
    user = os.getenv("DJANGO_SUPERUSER_USERNAME")
    password = os.getenv("DJANGO_SUPERUSER_PASSWORD")
    org_name = os.getenv("CVAT_ORG", "")
    proj_name = os.getenv("CVAT_PROJ", "default")
    label_file = Path("/home/django/labels.json")

    print(f"Target ORG name: {org_name}")
    print(f"Target PROJ name: {proj_name}")

    with make_client(server_url, credentials=(user, password)) as client:
        if org_name:
            print("Checking organization...")
            # Look up organizations by slug
            for _ in range(6):
                try:
                    org_list, _ = client.api_client.organizations_api.list(slug=org_name)
                    break
                except Exception as e:
                    print("Waiting for CVAT backend:", e)
                    time.sleep(5)
            if not org_list.results:
                print("Organization list is empty, creating a new one.")
                print(f"Organization '{org_name}' not found. Creating it now.")
                org_req = OrganizationWriteRequest(slug=org_name, name=org_name, contact={})
                created_org, _ = client.api_client.organizations_api.create(org_req)
                org_slug = created_org.slug
            else:
                org_slug = org_list.results[0].slug
                print(f"Organization '{org_slug}' found.")
            client.organization_slug = org_slug

        print("Checking for projects...")
        projects = client.projects.list()
        project = next((p for p in projects if p.name == proj_name), None)
        if not project:
            print(f"'{proj_name}' not found, creating it...")
            if not label_file.exists():
                print("Label file not found. Exiting.")
                sys.exit(1)
            with label_file.open() as f:
                labels_data = json.load(f)
            client.projects.create({"name":proj_name, "labels":labels_data})
            print(f"Created project '{proj_name}'.")
        else:
            print(f"'{proj_name}' is already present.")

if __name__ == "__main__":
    main()
