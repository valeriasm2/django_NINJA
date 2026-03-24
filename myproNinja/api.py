from datetime import date
from typing import List

from django.contrib.auth import authenticate as django_authenticate
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from ninja import File, NinjaAPI, Schema, UploadedFile
from ninja.security import HttpBasicAuth, HttpBearer
from pydantic import ConfigDict

from employees.models import Employee

api = NinjaAPI()


class BasicAuth(HttpBasicAuth):
    def authenticate(self, request, username, password):
        user = django_authenticate(username=username, password=password)
        if not user:
            return None
        token = user.auth_token
        if not token:
            import secrets

            token = secrets.token_hex(16)
            user.auth_token = token
            user.save(update_fields=["auth_token"])
        return token


class AuthBearer(HttpBearer):
    def authenticate(self, request, token):
        user_model = get_user_model()
        try:
            return user_model.objects.get(auth_token=token)
        except user_model.DoesNotExist:
            return None


@api.get("/hello")
def hello(request):
    return "Hello world"


@api.get("/token", auth=BasicAuth())
@api.get("/token/", auth=BasicAuth())
def obtenir_token(request):
    return {"token": request.auth}


class EmployeeIn(Schema):
    first_name: str
    last_name: str
    department_id: int = None
    birthdate: date = None

    model_config = ConfigDict(extra="forbid")


class EmployeePatch(Schema):
    first_name: str | None = None
    last_name: str | None = None
    department_id: int | None = None
    birthdate: date | None = None

    model_config = ConfigDict(extra="forbid")


class EmployeeOut(Schema):
    id: int
    first_name: str
    last_name: str
    department_id: int = None
    birthdate: date = None


@api.post("/employees")
def create_employee(request, payload: EmployeeIn, cv: File[UploadedFile] = None):
    payload_dict = payload.dict()
    employee = Employee(**payload_dict)
    if cv is not None:
        employee.cv.save(cv.name, cv)
    else:
        employee.save()
    return {"id": employee.id}


@api.get("/employees/{employee_id}", response=EmployeeOut)
def get_employee(request, employee_id: int):
    employee = get_object_or_404(Employee, id=employee_id)
    return employee


@api.get("/employees", response=List[EmployeeOut], auth=AuthBearer())
def list_employees(request):
    qs = Employee.objects.all()
    return qs


@api.put("/employees/{employee_id}")
def update_employee(request, employee_id: int, payload: EmployeeIn):
    employee = get_object_or_404(Employee, id=employee_id)
    for attr, value in payload.dict().items():
        setattr(employee, attr, value)
    employee.save()
    return {"success": True}


@api.patch("/employees/{employee_id}")
def partial_update_employee(request, employee_id: int, payload: EmployeePatch):
    employee = get_object_or_404(Employee, id=employee_id)
    for attr, value in payload.dict(exclude_unset=True).items():
        setattr(employee, attr, value)
    employee.save()
    return {"success": True}


@api.delete("/employees/{employee_id}")
def delete_employee(request, employee_id: int):
    employee = get_object_or_404(Employee, id=employee_id)
    employee.delete()
    return {"success": True}
