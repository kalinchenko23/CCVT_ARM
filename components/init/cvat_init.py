import os, sys, json, time
from pathlib import Path
from cvat_sdk import make_client
from cvat_sdk.api_client.exceptions import NotFoundException
from cvat_sdk.api_client.models import OrganizationWriteRequest

def main():
    print("▶️ Beginning CVAT initialization process...")
    server_url = "http://cvat-server:8080"
    user = os.getenv("DJANGO_SUPERUSER_USERNAME")
    password = os.getenv("DJANGO_SUPERUSER_PASSWORD")
    org_name = os.getenv("CVAT_ORG", "")
    proj_name = os.getenv("CVAT_PROJ", "default")
    label_files = [Path("/home/django/cvat_init/labels/labels.json"),
                   Path("/home/django/cvat_init/labels/labels-air.json"), 
                   Path("/home/django/cvat_init/labels/labels-land.json"),
                   Path("/home/django/cvat_init/labels/labels-sea.json")
                   ]

    print(f"📝 Target ORG name: {org_name}")
    print(f"📝 Target PROJ name: {proj_name} - also creating air, land, and sea projects.")

    with make_client(server_url, credentials=(user, password)) as client:
        if org_name:
            print("\n⌛ Checking organization...")
            # Look up organizations by slug
            for _ in range(6):
                try:
                    org_list, _ = client.api_client.organizations_api.list(slug=org_name)
                    break
                except Exception as e:
                    print("⌛ Waiting for CVAT backend:", e)
                    time.sleep(5)
            if not org_list.results:
                print("🚧 Organization list is empty, creating a new one...")
                org_req = OrganizationWriteRequest(slug=org_name, name=org_name, contact={})
                created_org, _ = client.api_client.organizations_api.create(org_req)
                org_slug = created_org.slug
                print(f"✅ Created organization '{org_slug}'")
            else:
                org_slug = next((o.slug for o in org_list.results if o.slug == org_name), None)
                if not org_slug:
                    print(f"🚧 Organization '{org_name}' not found. Creating it now.")
                    org_req = OrganizationWriteRequest(slug=org_name, name=org_name, contact={})
                    created_org, _ = client.api_client.organizations_api.create(org_req)
                    org_slug = created_org.slug
                    print(f"✅ Created organization '{org_slug}'\n")
                else: print(f"✅ Organization '{org_slug}' is already present.")
            client.organization_slug = org_slug

        print("\n⌛ Checking for projects...")
        domains = ['', '-air', '-land', '-sea']
        projects = client.projects.list()
        for idx, domain in enumerate(domains):
            proj_name_domain = f'{proj_name}{domain}'
            project = next((p for p in projects if p.name == proj_name_domain), None)
            if not project:
                print(f"🚧 '{proj_name_domain}' not found, creating it...")
                label_file = label_files[idx]
                if not label_file.exists():
                    print(f"❌ Label file for {domain} domain not found. Exiting.")
                    sys.exit(1)
                with label_file.open() as f:
                    labels_data = json.load(f)
                client.projects.create({"name":proj_name_domain, "labels":labels_data})
                print(f"✅ Created project '{proj_name_domain}'.\n")
            else:
                print(f"✅ Project '{proj_name_domain}' is already present.")
    
    print("🎉 CVAT initialization complete! Exiting process.")

if __name__ == "__main__":
    main()
