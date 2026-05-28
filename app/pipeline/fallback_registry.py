# Pre-compiled high-quality templates for standard app requests
# Used when Groq API Key is not set or when local fallback mode is selected.

CRM_TEMPLATE = {
    "intent": {
        "app_type": "CRM",
        "features": ["authentication", "contacts_management", "sales_dashboard", "role_based_access", "payments"],
        "roles": ["admin", "sales_rep", "customer"],
        "assumptions": [
            "Users will authenticate using email and password.",
            "Payments are handled through a checkout transaction log.",
            "Sales representatives can manage contacts assigned to them.",
            "Admins have global view and user management capabilities."
        ],
        "missing_requirements": [
            "Specific payment gateway not requested. Fallback to generic transaction log."
        ],
        "ambiguities": [
            "Whether customer contacts should be globally visible or scoped by sales representative."
        ]
    },
    "architect": {
        "entities": ["users", "contacts", "transactions"],
        "pages": ["Login", "Dashboard", "Contacts", "Transactions"],
        "permissions": {
            "admin": ["view_dashboard", "manage_contacts", "manage_users", "view_transactions"],
            "sales_rep": ["view_dashboard", "manage_contacts"],
            "customer": ["view_dashboard", "make_payment", "view_transactions"]
        },
        "relationships": [
            {"source": "users", "target": "contacts", "type": "one-to-many"},
            {"source": "users", "target": "transactions", "type": "one-to-many"}
        ],
        "flows": [
            "Sales representative logs in, registers new leads, and updates customer details.",
            "Admin views performance dashboards, checks payment transactions, and audits accounts."
        ],
        "modules": ["AuthModule", "ContactsModule", "BillingModule"]
    },
    "schemas": {
        "db": {
            "tables": [
                {
                    "name": "users",
                    "columns": [
                        {"name": "id", "type": "INTEGER", "primary_key": True, "nullable": False, "unique": True},
                        {"name": "email", "type": "TEXT", "primary_key": False, "nullable": False, "unique": True},
                        {"name": "password_hash", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False},
                        {"name": "role", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False, "default": "sales_rep"}
                    ],
                    "indexes": ["email"]
                },
                {
                    "name": "contacts",
                    "columns": [
                        {"name": "id", "type": "INTEGER", "primary_key": True, "nullable": False, "unique": True},
                        {"name": "first_name", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False},
                        {"name": "last_name", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False},
                        {"name": "email", "type": "TEXT", "primary_key": False, "nullable": True, "unique": False},
                        {"name": "phone", "type": "TEXT", "primary_key": False, "nullable": True, "unique": False},
                        {"name": "company", "type": "TEXT", "primary_key": False, "nullable": True, "unique": False},
                        {"name": "assigned_to", "type": "INTEGER", "primary_key": False, "nullable": False, "unique": False, "foreign_key": "users.id"}
                    ],
                    "indexes": ["assigned_to"]
                },
                {
                    "name": "transactions",
                    "columns": [
                        {"name": "id", "type": "INTEGER", "primary_key": True, "nullable": False, "unique": True},
                        {"name": "amount", "type": "REAL", "primary_key": False, "nullable": False, "unique": False},
                        {"name": "status", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False, "default": "pending"},
                        {"name": "user_id", "type": "INTEGER", "primary_key": False, "nullable": False, "unique": False, "foreign_key": "users.id"},
                        {"name": "created_at", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False}
                    ],
                    "indexes": ["user_id"]
                }
            ]
        },
        "api": {
            "routes": [
                {
                    "path": "/users",
                    "method": "GET",
                    "description": "List all active users",
                    "summary": "Get all users",
                    "response_model": "User[]",
                    "handler_code_hint": "read_all",
                    "target_table": "users"
                },
                {
                    "path": "/users",
                    "method": "POST",
                    "description": "Create a new user account",
                    "summary": "Create user",
                    "request_body": {"email": "str", "password_hash": "str", "role": "str"},
                    "response_model": "User",
                    "handler_code_hint": "create",
                    "target_table": "users"
                },
                {
                    "path": "/contacts",
                    "method": "GET",
                    "description": "List all client contacts",
                    "summary": "Get all contacts",
                    "response_model": "Contact[]",
                    "handler_code_hint": "read_all",
                    "target_table": "contacts"
                },
                {
                    "path": "/contacts",
                    "method": "POST",
                    "description": "Create a new customer contact",
                    "summary": "Create contact",
                    "request_body": {"first_name": "str", "last_name": "str", "email": "str", "phone": "str", "company": "str", "assigned_to": "int"},
                    "response_model": "Contact",
                    "handler_code_hint": "create",
                    "target_table": "contacts"
                },
                {
                    "path": "/contacts/{id}",
                    "method": "PUT",
                    "description": "Update specific contact details",
                    "summary": "Update contact",
                    "request_body": {"first_name": "str", "last_name": "str", "email": "str", "phone": "str", "company": "str", "assigned_to": "int"},
                    "response_model": "Contact",
                    "handler_code_hint": "update",
                    "target_table": "contacts"
                },
                {
                    "path": "/contacts/{id}",
                    "method": "DELETE",
                    "description": "Remove contact record",
                    "summary": "Delete contact",
                    "response_model": "dict",
                    "handler_code_hint": "delete",
                    "target_table": "contacts"
                },
                {
                    "path": "/transactions",
                    "method": "GET",
                    "description": "List payment transactions",
                    "summary": "Get all transactions",
                    "response_model": "Transaction[]",
                    "handler_code_hint": "read_all",
                    "target_table": "transactions"
                },
                {
                    "path": "/transactions",
                    "method": "POST",
                    "description": "Log a payment transaction",
                    "summary": "Create transaction",
                    "request_body": {"amount": "float", "status": "str", "user_id": "int", "created_at": "str"},
                    "response_model": "Transaction",
                    "handler_code_hint": "create",
                    "target_table": "transactions"
                }
            ]
        },
        "auth": {
            "rules": [
                {"path": "/users", "method": "GET", "roles_allowed": ["admin"]},
                {"path": "/users", "method": "POST", "roles_allowed": ["admin"]},
                {"path": "/contacts", "method": "GET", "roles_allowed": ["admin", "sales_rep"]},
                {"path": "/contacts", "method": "POST", "roles_allowed": ["admin", "sales_rep"]},
                {"path": "/contacts/{id}", "method": "PUT", "roles_allowed": ["admin", "sales_rep"]},
                {"path": "/contacts/{id}", "method": "DELETE", "roles_allowed": ["admin"]},
                {"path": "/transactions", "method": "GET", "roles_allowed": ["admin", "customer"]},
                {"path": "/transactions", "method": "POST", "roles_allowed": ["admin", "customer"]}
            ]
        },
        "business": {
            "validations": [
                {"table": "users", "field": "email", "rule_type": "email", "params": {}},
                {"table": "contacts", "field": "first_name", "rule_type": "min_length", "params": {"value": 1}},
                {"table": "transactions", "field": "amount", "rule_type": "max_value", "params": {"value": 100000.0}}
            ],
            "triggers": []
        },
        "ui": {
            "pages": [
                {
                    "name": "Login",
                    "route": "/login",
                    "components": [
                        {
                            "name": "LoginForm",
                            "type": "form",
                            "props": {
                                "title": "CRM Login",
                                "fields": [
                                    {"name": "email", "label": "Email Address", "type": "email", "placeholder": "name@company.com"},
                                    {"name": "password", "label": "Password", "type": "password", "placeholder": "••••••••"}
                                ]
                            },
                            "events": {"submit": "loginUser"}
                        }
                    ]
                },
                {
                    "name": "Dashboard",
                    "route": "/dashboard",
                    "components": [
                        {
                            "name": "MetricsGrid",
                            "type": "card",
                            "props": {"title": "Active Contacts", "metric": "142", "subtitle": "Lead Conversion rate: 12%"}
                        },
                        {
                            "name": "PipelineChart",
                            "type": "chart",
                            "props": {"title": "Monthly Deal Flow", "chart_type": "bar"}
                        }
                    ]
                },
                {
                    "name": "Contacts",
                    "route": "/contacts",
                    "components": [
                        {
                            "name": "ContactsTable",
                            "type": "table",
                            "props": {
                                "title": "Directory",
                                "headers": ["first_name", "last_name", "email", "phone", "company", "assigned_to"],
                                "api_endpoint": "/contacts"
                            },
                            "events": {"rowClick": "editContact"}
                        },
                        {
                            "name": "AddContactForm",
                            "type": "form",
                            "props": {
                                "title": "Register Lead",
                                "fields": [
                                    {"name": "first_name", "label": "First Name", "type": "text"},
                                    {"name": "last_name", "label": "Last Name", "type": "text"},
                                    {"name": "email", "label": "Email", "type": "email"},
                                    {"name": "phone", "label": "Phone", "type": "text"},
                                    {"name": "company", "label": "Company", "type": "text"},
                                    {"name": "assigned_to", "label": "Sales Rep ID", "type": "number"}
                                ]
                            },
                            "events": {"submit": "createContact"}
                        }
                    ]
                }
            ]
        }
    }
}

SCHOOL_TEMPLATE = {
    "intent": {
        "app_type": "School Portal",
        "features": ["authentication", "student_roster", "gradebook", "attendance_tracker"],
        "roles": ["teacher", "student", "parent"],
        "assumptions": [
            "Teachers can submit grades and mark attendance.",
            "Students can view their own report cards.",
            "Parents can see reports for their children."
        ],
        "missing_requirements": [
            "Class schedule format was unspecified (assumed generic course listings)."
        ],
        "ambiguities": [
            "How teachers are assigned to specific courses."
        ]
    },
    "architect": {
        "entities": ["users", "students", "grades", "attendance"],
        "pages": ["Dashboard", "Roster", "Grades", "Attendance"],
        "permissions": {
            "teacher": ["view_dashboard", "manage_students", "manage_grades", "manage_attendance"],
            "student": ["view_dashboard", "view_grades"],
            "parent": ["view_dashboard", "view_grades", "view_attendance"]
        },
        "relationships": [
            {"source": "users", "target": "students", "type": "one-to-one"},
            {"source": "students", "target": "grades", "type": "one-to-many"},
            {"source": "students", "target": "attendance", "type": "one-to-many"}
        ],
        "flows": [
            "Teacher inputs end-of-term grades for a class roster.",
            "Student logs in to check attendance percentages and view math course grades."
        ],
        "modules": ["AuthModule", "AcademicsModule", "AttendanceModule"]
    },
    "schemas": {
        "db": {
            "tables": [
                {
                    "name": "users",
                    "columns": [
                        {"name": "id", "type": "INTEGER", "primary_key": True, "nullable": False, "unique": True},
                        {"name": "email", "type": "TEXT", "primary_key": False, "nullable": False, "unique": True},
                        {"name": "password_hash", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False},
                        {"name": "role", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False, "default": "student"}
                    ],
                    "indexes": ["email"]
                },
                {
                    "name": "students",
                    "columns": [
                        {"name": "id", "type": "INTEGER", "primary_key": True, "nullable": False, "unique": True},
                        {"name": "user_id", "type": "INTEGER", "primary_key": False, "nullable": False, "unique": True, "foreign_key": "users.id"},
                        {"name": "student_number", "type": "TEXT", "primary_key": False, "nullable": False, "unique": True},
                        {"name": "full_name", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False},
                        {"name": "grade_level", "type": "INTEGER", "primary_key": False, "nullable": False, "unique": False}
                    ],
                    "indexes": ["student_number"]
                },
                {
                    "name": "grades",
                    "columns": [
                        {"name": "id", "type": "INTEGER", "primary_key": True, "nullable": False, "unique": True},
                        {"name": "student_id", "type": "INTEGER", "primary_key": False, "nullable": False, "unique": False, "foreign_key": "students.id"},
                        {"name": "subject", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False},
                        {"name": "score", "type": "REAL", "primary_key": False, "nullable": False, "unique": False},
                        {"name": "graded_by", "type": "INTEGER", "primary_key": False, "nullable": False, "unique": False, "foreign_key": "users.id"}
                    ],
                    "indexes": ["student_id"]
                },
                {
                    "name": "attendance",
                    "columns": [
                        {"name": "id", "type": "INTEGER", "primary_key": True, "nullable": False, "unique": True},
                        {"name": "student_id", "type": "INTEGER", "primary_key": False, "nullable": False, "unique": False, "foreign_key": "students.id"},
                        {"name": "date", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False},
                        {"name": "status", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False, "default": "present"}
                    ],
                    "indexes": ["student_id"]
                }
            ]
        },
        "api": {
            "routes": [
                {
                    "path": "/users",
                    "method": "GET",
                    "description": "Retrieve users roster",
                    "summary": "Get users",
                    "response_model": "User[]",
                    "handler_code_hint": "read_all",
                    "target_table": "users"
                },
                {
                    "path": "/students",
                    "method": "GET",
                    "description": "Retrieve students information directory",
                    "summary": "Get students",
                    "response_model": "Student[]",
                    "handler_code_hint": "read_all",
                    "target_table": "students"
                },
                {
                    "path": "/students",
                    "method": "POST",
                    "description": "Enroll a new student",
                    "summary": "Enroll student",
                    "request_body": {"user_id": "int", "student_number": "str", "full_name": "str", "grade_level": "int"},
                    "response_model": "Student",
                    "handler_code_hint": "create",
                    "target_table": "students"
                },
                {
                    "path": "/grades",
                    "method": "GET",
                    "description": "Get academic grades roster",
                    "summary": "Get grades",
                    "response_model": "Grade[]",
                    "handler_code_hint": "read_all",
                    "target_table": "grades"
                },
                {
                    "path": "/grades",
                    "method": "POST",
                    "description": "Record a student grade entry",
                    "summary": "Record grade",
                    "request_body": {"student_id": "int", "subject": "str", "score": "float", "graded_by": "int"},
                    "response_model": "Grade",
                    "handler_code_hint": "create",
                    "target_table": "grades"
                },
                {
                    "path": "/attendance",
                    "method": "GET",
                    "description": "Query attendance records",
                    "summary": "Get attendance",
                    "response_model": "Attendance[]",
                    "handler_code_hint": "read_all",
                    "target_table": "attendance"
                },
                {
                    "path": "/attendance",
                    "method": "POST",
                    "description": "Log daily student attendance entry",
                    "summary": "Log attendance",
                    "request_body": {"student_id": "int", "date": "str", "status": "str"},
                    "response_model": "Attendance",
                    "handler_code_hint": "create",
                    "target_table": "attendance"
                }
            ]
        },
        "auth": {
            "rules": [
                {"path": "/users", "method": "GET", "roles_allowed": ["teacher"]},
                {"path": "/students", "method": "GET", "roles_allowed": ["teacher", "student", "parent"]},
                {"path": "/students", "method": "POST", "roles_allowed": ["teacher"]},
                {"path": "/grades", "method": "GET", "roles_allowed": ["teacher", "student", "parent"]},
                {"path": "/grades", "method": "POST", "roles_allowed": ["teacher"]},
                {"path": "/attendance", "method": "GET", "roles_allowed": ["teacher", "student", "parent"]},
                {"path": "/attendance", "method": "POST", "roles_allowed": ["teacher"]}
            ]
        },
        "business": {
            "validations": [
                {"table": "students", "field": "student_number", "rule_type": "min_length", "params": {"value": 5}},
                {"table": "grades", "field": "score", "rule_type": "max_value", "params": {"value": 100.0}},
                {"table": "attendance", "field": "status", "rule_type": "regex", "params": {"pattern": "^(present|absent|tardy)$"}}
            ],
            "triggers": []
        },
        "ui": {
            "pages": [
                {
                    "name": "Dashboard",
                    "route": "/dashboard",
                    "components": [
                        {
                            "name": "SchoolHeaderCard",
                            "type": "card",
                            "props": {"title": "Academics Hub", "metric": "Term 2", "subtitle": "Academic Year 2026"}
                        }
                    ]
                },
                {
                    "name": "Roster",
                    "route": "/roster",
                    "components": [
                        {
                            "name": "StudentsTable",
                            "type": "table",
                            "props": {
                                "title": "Enrolled Students",
                                "headers": ["student_number", "full_name", "grade_level"],
                                "api_endpoint": "/students"
                            }
                        },
                        {
                            "name": "EnrollmentForm",
                            "type": "form",
                            "props": {
                                "title": "Register Student Record",
                                "fields": [
                                    {"name": "user_id", "label": "User Profile ID", "type": "number"},
                                    {"name": "student_number", "label": "Student ID Code", "type": "text"},
                                    {"name": "full_name", "label": "Student Name", "type": "text"},
                                    {"name": "grade_level", "label": "Grade Level", "type": "number"}
                                ]
                            },
                            "events": {"submit": "enrollStudent"}
                        }
                    ]
                },
                {
                    "name": "Grades",
                    "route": "/grades",
                    "components": [
                        {
                            "name": "GradeBookTable",
                            "type": "table",
                            "props": {
                                "title": "Grade Records",
                                "headers": ["student_id", "subject", "score", "graded_by"],
                                "api_endpoint": "/grades"
                            }
                        },
                        {
                            "name": "GradeEntryForm",
                            "type": "form",
                            "props": {
                                "title": "Submit Student Mark",
                                "fields": [
                                    {"name": "student_id", "label": "Student ID", "type": "number"},
                                    {"name": "subject", "label": "Course Subject", "type": "text"},
                                    {"name": "score", "label": "Grade Score (%)", "type": "number"},
                                    {"name": "graded_by", "label": "Grader Teacher ID", "type": "number"}
                                ]
                            },
                            "events": {"submit": "submitGrade"}
                        }
                    ]
                }
            ]
        }
    }
}

ECOMMERCE_TEMPLATE = {
    "intent": {
        "app_type": "E-Commerce System",
        "features": ["authentication", "product_catalog", "shopping_cart", "checkout_orders"],
        "roles": ["customer", "store_admin"],
        "assumptions": [
            "Store administrators can add and update product catalog listings.",
            "Customers can place orders, which log details into an orders registry."
        ],
        "missing_requirements": [
            "Tax or shipping calculations left generic."
        ],
        "ambiguities": [
            "Whether multi-currency is required."
        ]
    },
    "architect": {
        "entities": ["users", "products", "orders"],
        "pages": ["Storefront", "ProductCatalog", "OrdersAudit"],
        "permissions": {
            "customer": ["view_products", "submit_orders"],
            "store_admin": ["manage_products", "audit_orders"]
        },
        "relationships": [
            {"source": "users", "target": "orders", "type": "one-to-many"},
            {"source": "products", "target": "orders", "type": "one-to-many"}
        ],
        "flows": [
            "Customer browses items, adds a laptop to cart, and pays via order checkout.",
            "Admin views sales summary report and modifies stock prices."
        ],
        "modules": ["AuthModule", "InventoryModule", "CheckoutModule"]
    },
    "schemas": {
        "db": {
            "tables": [
                {
                    "name": "users",
                    "columns": [
                        {"name": "id", "type": "INTEGER", "primary_key": True, "nullable": False, "unique": True},
                        {"name": "email", "type": "TEXT", "primary_key": False, "nullable": False, "unique": True},
                        {"name": "password_hash", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False},
                        {"name": "role", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False, "default": "customer"}
                    ],
                    "indexes": ["email"]
                },
                {
                    "name": "products",
                    "columns": [
                        {"name": "id", "type": "INTEGER", "primary_key": True, "nullable": False, "unique": True},
                        {"name": "name", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False},
                        {"name": "price", "type": "REAL", "primary_key": False, "nullable": False, "unique": False},
                        {"name": "stock", "type": "INTEGER", "primary_key": False, "nullable": False, "unique": False, "default": 0}
                    ],
                    "indexes": ["name"]
                },
                {
                    "name": "orders",
                    "columns": [
                        {"name": "id", "type": "INTEGER", "primary_key": True, "nullable": False, "unique": True},
                        {"name": "user_id", "type": "INTEGER", "primary_key": False, "nullable": False, "unique": False, "foreign_key": "users.id"},
                        {"name": "product_id", "type": "INTEGER", "primary_key": False, "nullable": False, "unique": False, "foreign_key": "products.id"},
                        {"name": "quantity", "type": "INTEGER", "primary_key": False, "nullable": False, "unique": False, "default": 1},
                        {"name": "total_cost", "type": "REAL", "primary_key": False, "nullable": False, "unique": False}
                    ],
                    "indexes": ["user_id"]
                }
            ]
        },
        "api": {
            "routes": [
                {
                    "path": "/products",
                    "method": "GET",
                    "description": "List inventory catalog",
                    "summary": "Get all products",
                    "response_model": "Product[]",
                    "handler_code_hint": "read_all",
                    "target_table": "products"
                },
                {
                    "path": "/products",
                    "method": "POST",
                    "description": "Add new inventory product",
                    "summary": "Create product",
                    "request_body": {"name": "str", "price": "float", "stock": "int"},
                    "response_model": "Product",
                    "handler_code_hint": "create",
                    "target_table": "products"
                },
                {
                    "path": "/orders",
                    "method": "GET",
                    "description": "View historical store orders",
                    "summary": "Get all orders",
                    "response_model": "Order[]",
                    "handler_code_hint": "read_all",
                    "target_table": "orders"
                },
                {
                    "path": "/orders",
                    "method": "POST",
                    "description": "Log an e-commerce order transaction",
                    "summary": "Create order",
                    "request_body": {"user_id": "int", "product_id": "int", "quantity": "int", "total_cost": "float"},
                    "response_model": "Order",
                    "handler_code_hint": "create",
                    "target_table": "orders"
                }
            ]
        },
        "auth": {
            "rules": [
                {"path": "/products", "method": "GET", "roles_allowed": ["customer", "store_admin"]},
                {"path": "/products", "method": "POST", "roles_allowed": ["store_admin"]},
                {"path": "/orders", "method": "GET", "roles_allowed": ["store_admin"]},
                {"path": "/orders", "method": "POST", "roles_allowed": ["customer", "store_admin"]}
            ]
        },
        "business": {
            "validations": [
                {"table": "products", "field": "price", "rule_type": "min_length", "params": {"value": 0}},
                {"table": "orders", "field": "quantity", "rule_type": "min_length", "params": {"value": 1}}
            ],
            "triggers": []
        },
        "ui": {
            "pages": [
                {
                    "name": "Catalog",
                    "route": "/catalog",
                    "components": [
                        {
                            "name": "ProductsGrid",
                            "type": "table",
                            "props": {
                                "title": "Products Directory",
                                "headers": ["name", "price", "stock"],
                                "api_endpoint": "/products"
                            }
                        },
                        {
                            "name": "AddProductForm",
                            "type": "form",
                            "props": {
                                "title": "Add Catalog Product",
                                "fields": [
                                    {"name": "name", "label": "Product Name", "type": "text"},
                                    {"name": "price", "label": "Store Price ($)", "type": "number"},
                                    {"name": "stock", "label": "Inventory Count", "type": "number"}
                                ]
                            },
                            "events": {"submit": "createProduct"}
                        }
                    ]
                },
                {
                    "name": "Orders",
                    "route": "/orders",
                    "components": [
                        {
                            "name": "OrdersTable",
                            "type": "table",
                            "props": {
                                "title": "Store Orders Summary",
                                "headers": ["user_id", "product_id", "quantity", "total_cost"],
                                "api_endpoint": "/orders"
                            }
                        },
                        {
                            "name": "OrderCheckoutForm",
                            "type": "form",
                            "props": {
                                "title": "Create Order Purchase",
                                "fields": [
                                    {"name": "user_id", "label": "User ID Profile", "type": "number"},
                                    {"name": "product_id", "label": "Catalog Product ID", "type": "number"},
                                    {"name": "quantity", "label": "Purchase Quantity", "type": "number"},
                                    {"name": "total_cost", "label": "Grand Total Cost ($)", "type": "number"}
                                ]
                            },
                            "events": {"submit": "createOrder"}
                        }
                    ]
                }
            ]
        }
    }
}

TASKBOARD_TEMPLATE = {
    "intent": {
        "app_type": "Task Management App",
        "features": ["authentication", "kanban_boards", "ticket_tracking"],
        "roles": ["member", "manager"],
        "assumptions": [
            "Managers can delete boards or cards.",
            "Members can post tickets and change board columns."
        ],
        "missing_requirements": [
            "Notification integrations are excluded."
        ],
        "ambiguities": [
            "Whether subtasks are supported."
        ]
    },
    "architect": {
        "entities": ["users", "boards", "tasks"],
        "pages": ["Dashboard", "KanbanBoard"],
        "permissions": {
            "member": ["view_boards", "manage_tasks"],
            "manager": ["manage_boards", "manage_tasks"]
        },
        "relationships": [
            {"source": "users", "target": "boards", "type": "one-to-many"},
            {"source": "boards", "target": "tasks", "type": "one-to-many"}
        ],
        "flows": [
            "Member registers, creates a kanban board, and logs work tickets.",
            "Manager updates column positions or audits card assignees."
        ],
        "modules": ["AuthModule", "TaskBoardModule"]
    },
    "schemas": {
        "db": {
            "tables": [
                {
                    "name": "users",
                    "columns": [
                        {"name": "id", "type": "INTEGER", "primary_key": True, "nullable": False, "unique": True},
                        {"name": "email", "type": "TEXT", "primary_key": False, "nullable": False, "unique": True},
                        {"name": "password_hash", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False},
                        {"name": "role", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False, "default": "member"}
                    ],
                    "indexes": ["email"]
                },
                {
                    "name": "boards",
                    "columns": [
                        {"name": "id", "type": "INTEGER", "primary_key": True, "nullable": False, "unique": True},
                        {"name": "title", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False},
                        {"name": "owner_id", "type": "INTEGER", "primary_key": False, "nullable": False, "unique": False, "foreign_key": "users.id"}
                    ],
                    "indexes": ["owner_id"]
                },
                {
                    "name": "tasks",
                    "columns": [
                        {"name": "id", "type": "INTEGER", "primary_key": True, "nullable": False, "unique": True},
                        {"name": "board_id", "type": "INTEGER", "primary_key": False, "nullable": False, "unique": False, "foreign_key": "boards.id"},
                        {"name": "title", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False},
                        {"name": "description", "type": "TEXT", "primary_key": False, "nullable": True, "unique": False},
                        {"name": "status", "type": "TEXT", "primary_key": False, "nullable": False, "unique": False, "default": "todo"}
                    ],
                    "indexes": ["board_id"]
                }
            ]
        },
        "api": {
            "routes": [
                {
                    "path": "/boards",
                    "method": "GET",
                    "description": "Get all task boards",
                    "summary": "Get boards",
                    "response_model": "Board[]",
                    "handler_code_hint": "read_all",
                    "target_table": "boards"
                },
                {
                    "path": "/boards",
                    "method": "POST",
                    "description": "Create a new kanban board",
                    "summary": "Create board",
                    "request_body": {"title": "str", "owner_id": "int"},
                    "response_model": "Board",
                    "handler_code_hint": "create",
                    "target_table": "boards"
                },
                {
                    "path": "/tasks",
                    "method": "GET",
                    "description": "Get all tasks list",
                    "summary": "Get tasks",
                    "response_model": "Task[]",
                    "handler_code_hint": "read_all",
                    "target_table": "tasks"
                },
                {
                    "path": "/tasks",
                    "method": "POST",
                    "description": "Log a task ticket",
                    "summary": "Create task",
                    "request_body": {"board_id": "int", "title": "str", "description": "str", "status": "str"},
                    "response_model": "Task",
                    "handler_code_hint": "create",
                    "target_table": "tasks"
                }
            ]
        },
        "auth": {
            "rules": [
                {"path": "/boards", "method": "GET", "roles_allowed": ["member", "manager"]},
                {"path": "/boards", "method": "POST", "roles_allowed": ["manager"]},
                {"path": "/tasks", "method": "GET", "roles_allowed": ["member", "manager"]},
                {"path": "/tasks", "method": "POST", "roles_allowed": ["member", "manager"]}
            ]
        },
        "business": {
            "validations": [
                {"table": "boards", "field": "title", "rule_type": "min_length", "params": {"value": 2}},
                {"table": "tasks", "field": "title", "rule_type": "min_length", "params": {"value": 2}}
            ],
            "triggers": []
        },
        "ui": {
            "pages": [
                {
                    "name": "Boards",
                    "route": "/boards",
                    "components": [
                        {
                            "name": "BoardsTable",
                            "type": "table",
                            "props": {
                                "title": "Task Boards Directory",
                                "headers": ["title", "owner_id"],
                                "api_endpoint": "/boards"
                            }
                        },
                        {
                            "name": "AddBoardForm",
                            "type": "form",
                            "props": {
                                "title": "Create Project Board",
                                "fields": [
                                    {"name": "title", "label": "Board Title", "type": "text"},
                                    {"name": "owner_id", "label": "Owner Profile ID", "type": "number"}
                                ]
                            },
                            "events": {"submit": "createBoard"}
                        }
                    ]
                },
                {
                    "name": "Tasks",
                    "route": "/tasks",
                    "components": [
                        {
                            "name": "TasksTable",
                            "type": "table",
                            "props": {
                                "title": "Work Items Checklist",
                                "headers": ["board_id", "title", "description", "status"],
                                "api_endpoint": "/tasks"
                            }
                        },
                        {
                            "name": "AddTaskForm",
                            "type": "form",
                            "props": {
                                "title": "Log Kanban Card",
                                "fields": [
                                    {"name": "board_id", "label": "Kanban Board ID", "type": "number"},
                                    {"name": "title", "label": "Card Summary", "type": "text"},
                                    {"name": "description", "label": "Detailed Tasks", "type": "text"},
                                    {"name": "status", "label": "Workflow State", "type": "text"}
                                ]
                            },
                            "events": {"submit": "createTask"}
                        }
                    ]
                }
            ]
        }
    }
}


def find_matching_template(prompt: str) -> dict:
    """Matches prompt keywords to select the closest pre-built fallback application schema."""
    p_lower = prompt.lower()
    if any(x in p_lower for x in ["school", "education", "student", "teacher", "class", "grade"]):
        return SCHOOL_TEMPLATE
    elif any(x in p_lower for x in ["shop", "e-commerce", "ecommerce", "store", "product", "checkout", "cart", "catalog"]):
        return ECOMMERCE_TEMPLATE
    elif any(x in p_lower for x in ["kanban", "task", "ticket", "board", "project", "todo"]):
        return TASKBOARD_TEMPLATE
    else:
        # Default to CRM template for everything else (as requested in example: CRM with login, dashboard, roles, payments)
        return CRM_TEMPLATE
