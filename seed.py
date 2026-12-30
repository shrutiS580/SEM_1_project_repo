from datetime import date, datetime, timedelta, timezone

from models import db, User, Machine, WorkOrder, MaintenanceNote, ActivityLog


def _days_ago(days: int, hour: int = 10) -> datetime:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    return (now - timedelta(days=days)).replace(hour=hour, minute=15, second=0, microsecond=0)


def seed_database(app) -> None:
    """Idempotently create default administrator and realistic sample plant data."""
    with app.app_context():
        db.create_all()

        admin_email = app.config["DEFAULT_ADMIN_EMAIL"].lower()
        admin = User.query.filter_by(email=admin_email).first()
        if not admin:
            admin = User(
                tech_id="ADMIN-001",
                name=app.config["DEFAULT_ADMIN_NAME"],
                email=admin_email,
                role="admin",
                phone="+91 98000 00001",
                department="Production",
                designation="Plant Maintenance Administrator",
                joining_date=date(2023, 1, 15),
                is_active_account=True,
                created_at=_days_ago(180, 9),
            )
            admin.set_password(app.config["DEFAULT_ADMIN_PASSWORD"])
            db.session.add(admin)
            db.session.flush()

        # Only populate sample domain records when the plant database is fresh
        if Machine.query.count() > 0 or User.query.filter_by(role="technician").count() > 0:
            db.session.commit()
            return

        # ── Seed Technicians ────────────────────────────────────────────────
        tech_specs = [
            {
                "tech_id": "TECH-101",
                "name": "Rajesh Kulkarni",
                "email": "rajesh.kulkarni@maintainiq.local",
                "phone": "+91 98201 44101",
                "department": "CNC & Machining",
                "designation": "Senior Mechanical Technician",
                "joining_date": date(2023, 3, 12),
                "is_active_account": True,
                "password": "Tech@101",
            },
            {
                "tech_id": "TECH-102",
                "name": "Priya Nair",
                "email": "priya.nair@maintainiq.local",
                "phone": "+91 98201 44102",
                "department": "Electrical",
                "designation": "Electrical Maintenance Engineer",
                "joining_date": date(2023, 7, 1),
                "is_active_account": True,
                "password": "Tech@102",
            },
            {
                "tech_id": "TECH-103",
                "name": "Arjun Deshmukh",
                "email": "arjun.deshmukh@maintainiq.local",
                "phone": "+91 98201 44103",
                "department": "Hydraulics",
                "designation": "Hydraulics Specialist",
                "joining_date": date(2024, 1, 20),
                "is_active_account": True,
                "password": "Tech@103",
            },
            {
                "tech_id": "TECH-104",
                "name": "Meera Iyer",
                "email": "meera.iyer@maintainiq.local",
                "phone": "+91 98201 44104",
                "department": "Packaging",
                "designation": "Automation Technician",
                "joining_date": date(2024, 5, 6),
                "is_active_account": True,
                "password": "Tech@104",
            },
            {
                "tech_id": "TECH-105",
                "name": "Vikram Singh",
                "email": "vikram.singh@maintainiq.local",
                "phone": "+91 98201 44105",
                "department": "HVAC & Utilities",
                "designation": "Utility Plant Technician",
                "joining_date": date(2024, 9, 14),
                "is_active_account": True,
                "password": "Tech@105",
            },
            {
                "tech_id": "TECH-106",
                "name": "Sanjay Verma",
                "email": "sanjay.verma@maintainiq.local",
                "phone": "+91 98201 44106",
                "department": "Assembly",
                "designation": "Junior Maintenance Technician",
                "joining_date": date(2022, 11, 2),
                "is_active_account": False,
                "password": "Tech@106",
            },
        ]

        techs = {}
        for spec in tech_specs:
            pw = spec.pop("password")
            u = User(role="technician", created_at=_days_ago(150, 9), **spec)
            u.set_password(pw)
            db.session.add(u)
            techs[u.tech_id] = u
        db.session.flush()

        # ── Seed Machines ───────────────────────────────────────────────────
        machine_specs = [
            ("MCH-101", "Haas ST-20 CNC Lathe", "CNC Lathe", "CNC & Machining", "Hall A - Bay 01", date(2022, 4, 18), "Running",
             "Primary precision turning center for steel shafts and flange housings."),
            ("MCH-102", "Schuler 250T Hydraulic Press", "Hydraulic Press", "Hydraulics", "Hall B - Bay 03", date(2021, 9, 10), "Breakdown",
             "Heavy stamping hydraulic press with dual safety light curtains."),
            ("MCH-103", "BeltMaster Assembly Conveyor #1", "Conveyor System", "Assembly", "Hall A - Line 02", date(2023, 2, 14), "Running",
             "Variable-speed modular conveyor feeding final sub-assembly stations."),
            ("MCH-104", "Arburg Allrounder 570C", "Injection Molding", "Production", "Hall C - Bay 01", date(2022, 8, 25), "Under Maintenance",
             "Thermoplastic molding unit producing precision enclosure housings."),
            ("MCH-105", "Atlas Copco GA-75 Compressor", "Air Compressor", "HVAC & Utilities", "Utility Block - East", date(2020, 11, 5), "Running",
             "Rotary screw plant air compressor supplying 8 bar main manifold."),
            ("MCH-106", "Trane Process Chiller Unit", "Industrial Chiller", "HVAC & Utilities", "Utility Block - North", date(2021, 6, 30), "Running",
             "Closed-loop chilled water system serving molding and CNC cooling lines."),
            ("MCH-107", "FANUC Arc Mate 120iD", "Welding Robot", "Assembly", "Hall A - Cell 04", date(2023, 10, 12), "Running",
             "Six-axis automated MIG welding cell for structural chassis frames."),
            ("MCH-108", "Bosch AutoPack Carton Line", "Packaging Line", "Packaging", "Hall D - Bay 02", date(2022, 12, 1), "Under Maintenance",
             "High-speed cartoning, shrink wrap, and inline checkweigher line."),
            ("MCH-109", "Cummins 500kVA DG Set", "Power Generator", "Electrical", "Substation Yard", date(2020, 3, 22), "Running",
             "Standby diesel generator with automatic transfer switch panel."),
            ("MCH-110", "Demag 10T Overhead Crane", "Overhead Crane", "Production", "Hall B - Span 01", date(2019, 7, 19), "Breakdown",
             "Double-girder bridge crane handling die blocks and heavy tooling."),
            ("MCH-111", "Servo Torque Assembly Station #4", "Assembly Station", "Assembly", "Hall A - Line 05", date(2024, 1, 9), "Running",
             "DC electric nutrunner station with PLC torque angle verification."),
            ("MCH-112", "Thermax Steam Boiler #2", "Boiler System", "HVAC & Utilities", "Utility Block - West", date(2018, 5, 16), "Inactive",
             "Reserve auxiliary steam boiler kept offline for seasonal peak demand."),
        ]

        machines = {}
        for mid, mname, mtype, dept, loc, inst_date, status, desc in machine_specs:
            m = Machine(
                machine_id=mid,
                name=mname,
                machine_type=mtype,
                department=dept,
                location=loc,
                installation_date=inst_date,
                status=status,
                description=desc,
                created_at=_days_ago(160, 8),
            )
            db.session.add(m)
            machines[mid] = m
        db.session.flush()

        today = date.today()
        year = today.year

        # ── Seed Work Orders ────────────────────────────────────────────────
        wo_specs = [
            (f"WO-{year}-001", "Quarterly Spindle Alignment & Lubrication", "MCH-101", "TECH-101", "Preventive", "Medium", "Completed",
             today - timedelta(days=42), 3.0, 2.8, _days_ago(50), _days_ago(42),
             "Inspect spindle runout, replace chuck grease, flush coolant nozzles, and verify backlash."),
            (f"WO-{year}-002", "Replace Main Seal on Hydraulic Ram", "MCH-102", "TECH-103", "Breakdown", "Critical", "In Progress",
             today + timedelta(days=1), 8.0, 4.5, _days_ago(2), None,
             "Hydraulic pressure dropped below 120 bar during deep-draw cycle. Isolate power, strip main cylinder seal kit, and pressure-test."),
            (f"WO-{year}-003", "Conveyor Belt Tension & Bearing Check", "MCH-103", "TECH-104", "Inspection", "Low", "Completed",
             today - timedelta(days=34), 2.0, 1.5, _days_ago(38), _days_ago(34),
             "Verify belt tracking, tighten tensioner bolts, and inspect idler rollers for wear noise."),
            (f"WO-{year}-004", "Nozzle Heater Band Replacement", "MCH-104", "TECH-102", "Corrective", "High", "In Progress",
             today + timedelta(days=2), 5.0, 2.0, _days_ago(3), None,
             "Zone 3 heater band failed thermal continuity test. Replace band, re-terminate thermocouple, and confirm PID ramp."),
            (f"WO-{year}-005", "Air Intake Filter & Oil Separator Service", "MCH-105", "TECH-105", "Preventive", "Medium", "Completed",
             today - timedelta(days=20), 4.0, 3.6, _days_ago(25), _days_ago(20),
             "Replace air intake cartridge, oil separator element, and sample compressor lubricant for moisture."),
            (f"WO-{year}-006", "Chiller Condenser Coil Descaling", "MCH-106", "TECH-105", "Preventive", "Medium", "Pending",
             today + timedelta(days=5), 6.0, None, _days_ago(4), None,
             "Flush condenser coils using approved descaling solution and verify approach temperature delta."),
            (f"WO-{year}-007", "Weld Torch Wire Feeder Calibration", "MCH-107", "TECH-101", "Calibration", "Medium", "Completed",
             today - timedelta(days=12), 2.5, 2.5, _days_ago(16), _days_ago(12),
             "Calibrate feed roll torque, replace contact tip, and confirm weld current stability across test coupon."),
            (f"WO-{year}-008", "Photoeye Sensor Fault on Carton Gate", "MCH-108", "TECH-104", "Corrective", "High", "In Progress",
             today + timedelta(days=1), 3.5, 1.5, _days_ago(1), None,
             "Intermittent carton jams caused by misaligned photoelectric sensor. Replace reflector bracket and tune sensitivity."),
            (f"WO-{year}-009", "DG Set Load Bank Monthly Run Test", "MCH-109", "TECH-102", "Inspection", "Medium", "Completed",
             today - timedelta(days=8), 2.0, 2.0, _days_ago(11), _days_ago(8),
             "Perform 60-minute load bank exercise, verify battery float voltage, and inspect coolant hoses."),
            (f"WO-{year}-010", "Hoist Brake Contactor Failure", "MCH-110", "TECH-102", "Breakdown", "Critical", "Pending",
             today + timedelta(days=0), 6.0, None, _days_ago(1), None,
             "Crane hoist tripped overload relay during die lift. Lockout/tagout required. Test contactor coils and brake gap."),
            (f"WO-{year}-011", "Servo Torque Transducer Recalibration", "MCH-111", "TECH-101", "Calibration", "High", "Pending",
             today + timedelta(days=3), 3.0, None, _days_ago(2), None,
             "Annual ISO torque traceability check against master digital analyzer across 12–45 Nm range."),
            (f"WO-{year}-012", "Annual Pressure Relief Valve Inspection", "MCH-112", "TECH-103", "Inspection", "Low", "On Hold",
             today + timedelta(days=14), 4.0, 1.0, _days_ago(10), None,
             "Awaiting external boiler inspector slot before conducting hydrostatic safety valve lift test."),
            (f"WO-{year}-013", "Hydraulic Oil Viscosity Sampling", "MCH-102", "TECH-103", "Preventive", "High", "Completed",
             today - timedelta(days=62), 1.5, 1.5, _days_ago(66), _days_ago(62),
             "Collected reservoir sample and dispatched to lab; particulate count within ISO 4406 threshold."),
            (f"WO-{year}-014", "Main Distribution Panel Thermography", "MCH-109", "TECH-102", "Inspection", "High", "Completed",
             today - timedelta(days=85), 3.0, 3.2, _days_ago(90), _days_ago(85),
             "Scanned busbars and MCCB lugs under 75% load. Tightened terminal L2 showing +9°C rise."),
        ]

        work_orders = {}
        for (oid, title, mid, tid, mtype, prio, status, due, est, act, created, completed, desc) in wo_specs:
            started = created + timedelta(hours=4) if status in ("In Progress", "On Hold", "Completed") else None
            wo = WorkOrder(
                order_id=oid,
                title=title,
                description=desc,
                machine_id=machines[mid].id,
                technician_id=techs[tid].id,
                created_by_id=admin.id,
                maintenance_type=mtype,
                priority=prio,
                status=status,
                due_date=due,
                estimated_hours=est,
                actual_hours=act,
                started_at=started,
                completed_at=completed,
                created_at=created,
                updated_at=completed or created,
            )
            db.session.add(wo)
            work_orders[oid] = wo
        db.session.flush()

        # ── Seed Maintenance Notes ──────────────────────────────────────────
        notes_specs = [
            (f"WO-{year}-001", "TECH-101", "Repair", "Spindle runout measured at 0.004 mm (within spec). Greased chuck jaws and cleared coolant strainers.", "Mobilux EP2 Grease (400g)", 650.0, _days_ago(42, 14)),
            (f"WO-{year}-002", "TECH-103", "Diagnosis", "Oil weep spotted at main cylinder gland packing. Confirmed pressure decay from 180 bar to 105 bar.", "", 0.0, _days_ago(2, 11)),
            (f"WO-{year}-002", "TECH-103", "Parts Replaced", "Drained manifold, extracted worn wiper and piston seals. Installing Viton high-pressure seal kit.", "Parker Seal Kit #PK-250V", 14800.0, _days_ago(1, 15)),
            (f"WO-{year}-003", "TECH-104", "Inspection", "Belt tracking centered within ±2 mm. No bearing heat anomalies found on IR gun.", "", 0.0, _days_ago(34, 16)),
            (f"WO-{year}-004", "TECH-102", "Diagnosis", "Zone 3 band open-circuit (∞ Ω). Ordered replacement ceramic heater band from stores.", "", 0.0, _days_ago(2, 13)),
            (f"WO-{year}-005", "TECH-105", "Parts Replaced", "Replaced intake filter and separator cartridge. Oil clarity good; ran 20-min pressure test.", "Atlas Filter Kit #2901-08", 8200.0, _days_ago(20, 15)),
            (f"WO-{year}-007", "TECH-101", "Repair", "Adjusted feed roller tension and swapped worn 1.0 mm contact tip. Test weld passed visual check.", "MIG Contact Tip 1.0mm (2 pcs)", 480.0, _days_ago(12, 13)),
            (f"WO-{year}-008", "TECH-104", "Status Update", "Re-aligned emitter bracket; monitoring line for 2 shifts to confirm zero false trips.", "L-Bracket Fastener Kit", 320.0, _days_ago(1, 16)),
            (f"WO-{year}-009", "TECH-102", "Inspection", "Steady 415V output at 65% load. Battery bank holding 27.4V float.", "", 0.0, _days_ago(8, 12)),
            (f"WO-{year}-014", "TECH-102", "Repair", "Re-torqued L2 busbar lug to 48 Nm and applied conductive oxide inhibitor.", "Torque Seal Paint", 250.0, _days_ago(85, 17)),
        ]
        for oid, tid, ntype, content, parts, cost, created in notes_specs:
            db.session.add(
                MaintenanceNote(
                    work_order_id=work_orders[oid].id,
                    author_id=techs[tid].id,
                    note_type=ntype,
                    content=content,
                    parts_used=parts or None,
                    cost=cost,
                    created_at=created,
                )
            )

        # ── Seed Activity Log ───────────────────────────────────────────────
        activities = [
            (admin.id, "SYSTEM_INIT", "System", "INIT", "MaintainIQ database initialized with baseline plant records.", _days_ago(90, 9)),
            (admin.id, "MACHINE_CREATED", "Machine", "MCH-102", "Registered Schuler 250T Hydraulic Press in Hydraulics.", _days_ago(80, 10)),
            (techs["TECH-102"].id, "WORK_ORDER_COMPLETED", "WorkOrder", f"WO-{year}-014", "Completed thermography scan on Cummins 500kVA DG Set.", _days_ago(85, 17)),
            (techs["TECH-101"].id, "WORK_ORDER_COMPLETED", "WorkOrder", f"WO-{year}-001", "Completed quarterly spindle alignment on Haas ST-20 CNC Lathe.", _days_ago(42, 15)),
            (techs["TECH-105"].id, "WORK_ORDER_COMPLETED", "WorkOrder", f"WO-{year}-005", "Completed air compressor filter & oil separator service.", _days_ago(20, 16)),
            (admin.id, "WORK_ORDER_ASSIGNED", "WorkOrder", f"WO-{year}-002", "Assigned critical breakdown WO to Arjun Deshmukh (TECH-103).", _days_ago(2, 9)),
            (techs["TECH-103"].id, "NOTE_ADDED", "WorkOrder", f"WO-{year}-002", "Logged Parts Replaced note for Parker Seal Kit #PK-250V.", _days_ago(1, 15)),
            (admin.id, "WORK_ORDER_CREATED", "WorkOrder", f"WO-{year}-010", "Created critical hoist brake contactor breakdown work order.", _days_ago(1, 10)),
            (techs["TECH-104"].id, "WORK_ORDER_UPDATED", "WorkOrder", f"WO-{year}-008", "Updated status of Carton Gate Photoeye fault to In Progress.", _days_ago(1, 16)),
            (admin.id, "TECHNICIAN_DEACTIVATED", "User", "TECH-106", "Deactivated account for Sanjay Verma (Assembly).", _days_ago(5, 14)),
        ]
        for uid, action, etype, eid, desc, ts in activities:
            db.session.add(
                ActivityLog(
                    user_id=uid,
                    action=action,
                    entity_type=etype,
                    entity_id=eid,
                    description=desc,
                    ip_address="127.0.0.1",
                    created_at=ts,
                )
            )

        db.session.commit()
