import csv
from django.core.management.base import BaseCommand
from records.models import VehicleMake, VehicleModel  # Adjust according to your project

class Command(BaseCommand):
    help = "Import vehicle makes and models from a CSV file"

    def handle(self, *args, **kwargs):
        csv_file_path = 'C:/Users/PSDT/Desktop/traffic/csv.csv'

        # Open and read the CSV file
        with open(csv_file_path, newline='', encoding='utf-8') as csvfile:
            reader = csv.reader(csvfile, delimiter=';')
            for row in reader:
                make_name = row[0].strip()
                model_name = row[1].strip()

                # Get or create VehicleMake
                vehicle_make, created = VehicleMake.objects.get_or_create(name=make_name)

                # Create VehicleModel and associate it with the VehicleMake
                VehicleModel.objects.get_or_create(name=model_name, make=vehicle_make)

        self.stdout.write(self.style.SUCCESS('Vehicle makes and models imported successfully!'))
