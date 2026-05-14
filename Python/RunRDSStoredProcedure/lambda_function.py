import pymysql
import os

def lambda_handler(event, context):

    try:

        # Extract database config from environment
									 
        host = os.environ['DB_HOST']
        user = os.environ['DB_USER']
        password = os.environ['DB_PASS']
        database = event['database']
        
        # Extract stored procedure name
        sp_name = event['spName']

        # Extract parameters if available
        parameters = event.get('parameters', [])  # Default to empty list if not provided

        # Connect to RDS
        conn = pymysql.connect(host=host, user=user, password=password, database=database)
        cursor = conn.cursor()

        # Execute stored procedure with or without parameters
        if parameters:
            cursor.callproc(sp_name, parameters)

            while True:
                rows = cursor.fetchall()
                print("Result set:", rows)
                if not cursor.nextset():
                    break

        else:
            cursor.callproc(sp_name)


        # Retrieve results
        results = []
        for result in cursor.fetchall():
            results.append(result)

										   
								 
										   
									 

        conn.commit()
        cursor.close()
        conn.close()

        return {
            "statusCode": 200,
            "body": results  # You can json.dumps(results) if needed
        }

    except Exception as e:
        raise Exception(f"Error executing stored procedure: {str(e)}")
